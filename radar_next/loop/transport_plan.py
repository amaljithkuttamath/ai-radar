"""Offline consent preview CLI. Never sends data or enables live transport."""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import sqlite3
import stat
import time

from radar_next.ledger import Ledger
from radar_next.loop.events import Journal, identity
from radar_next.loop.transport import workers, TransportBlocked
from radar_next.loop.worker import Driver

MAX_DB_BYTES = 256_000_000
INTEGRITY_TIMEOUT_SECONDS = 10
INTEGRITY_MAX_VM_STEPS = 20_000_000
INTEGRITY_PROGRESS_INTERVAL = 1000


def _file_identity(s):
    return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)


def _validate_header(header,file_size):
    if len(header)<100 or header[:16]!=b"SQLite format 3\x00" or header[18:20]!=b"\x01\x01":
        raise TransportBlocked("quiescent rollback-journal SQLite database required")
    encoded_page_size=int.from_bytes(header[16:18],"big")
    page_size=65536 if encoded_page_size==1 else encoded_page_size
    if page_size<512 or page_size>65536 or page_size & (page_size-1):
        raise TransportBlocked("invalid SQLite page size")
    page_count=int.from_bytes(header[28:32],"big")
    # SQLite's header page count is valid only when nonzero and the file
    # change counter matches version-valid-for. Refuse legacy/stale headers.
    if (not page_count or header[24:28]!=header[92:96] or
            page_count*page_size!=file_size or file_size%page_size):
        raise TransportBlocked("invalid SQLite page count or exact file length")
    return page_size,page_count


def _snapshot_bytes(path):
    """Bounded in-memory file copy via non-following read-only POSIX FDs.

    Refuses symlink components, nonregular files, active SQLite sidecars and
    changed inode/size/times across read. Caller must supply quiescent local
    rollback-journal DBs; this is not an online backup of a changing DB.
    """
    path=Path(path)
    if ".." in path.parts:
        raise TransportBlocked("ambiguous local DB path")
    path=path.absolute()
    if not path.name:
        raise TransportBlocked("regular DB file required")
    with ExitStack() as stack:
        directory=os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        stack.callback(os.close,directory)
        for part in path.parts[1:-1]:
            directory=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=directory)
            stack.callback(os.close,directory)

        def reject_sidecars():
            for suffix in ("-journal","-wal","-shm"):
                try:
                    os.stat(path.name+suffix,dir_fd=directory,follow_symlinks=False)
                except FileNotFoundError:
                    continue
                raise TransportBlocked("SQLite sidecar present; close writers first")

        reject_sidecars()
        named_before=os.stat(path.name,dir_fd=directory,follow_symlinks=False)
        if not stat.S_ISREG(named_before.st_mode) or not 100<=named_before.st_size<=MAX_DB_BYTES:
            raise TransportBlocked("regular bounded SQLite file required")
        fd=os.open(path.name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=directory)
        stack.callback(os.close,fd)
        before=os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or _file_identity(before)!=_file_identity(named_before):
            raise TransportBlocked("regular bounded SQLite file required")
        # Read bounded bytes only, no temp file or original SQLite open.
        with os.fdopen(os.dup(fd),"rb") as source:
            header=source.read(100)
            _validate_header(header,before.st_size)
            raw=header+source.read(before.st_size-len(header)+1)
        after=os.fstat(fd)
        named=os.stat(path.name,dir_fd=directory,follow_symlinks=False)
        reject_sidecars()
        if len(raw)!=before.st_size or _file_identity(before)!=_file_identity(after) or _file_identity(after)!=_file_identity(named):
            raise TransportBlocked("SQLite file changed during preview snapshot")
        _validate_header(raw[:100],len(raw))
        return raw


def _verify_integrity(connection):
    """Abort non-ok or bounded-check failure; never expose SQLite error details."""
    began=time.monotonic()
    steps=0
    def should_stop():
        nonlocal steps
        steps+=INTEGRITY_PROGRESS_INTERVAL
        return int(steps>=INTEGRITY_MAX_VM_STEPS or time.monotonic()-began>=INTEGRITY_TIMEOUT_SECONDS)

    connection.set_progress_handler(should_stop,INTEGRITY_PROGRESS_INTERVAL)
    try:
        # No named table: full database, all reachable pages, free-list, and
        # indexes. Stop on first error; successful result must be sole "ok".
        result=connection.execute("PRAGMA integrity_check(1)").fetchall()
        if result!=[("ok",)] or time.monotonic()-began>=INTEGRITY_TIMEOUT_SECONDS:
            raise TransportBlocked("SQLite integrity check failed or exceeded budget")
    except sqlite3.DatabaseError:
        raise TransportBlocked("SQLite integrity check failed or exceeded budget") from None
    finally:
        connection.set_progress_handler(None,0)


def _memory_conn(path, *, rows=False):
    connection=sqlite3.connect(":memory:",isolation_level=None)
    try:
        if not hasattr(connection,"deserialize"):
            raise TransportBlocked("in-memory SQLite snapshot capability required")
        connection.deserialize(_snapshot_bytes(path))
        connection.execute("PRAGMA query_only=ON")
        connection.execute("PRAGMA temp_store=MEMORY")
        connection.execute("PRAGMA trusted_schema=OFF")
        _verify_integrity(connection)
        if rows:
            connection.row_factory=sqlite3.Row
        return connection
    except BaseException:
        connection.close()
        raise


class _PreviewDriver(Driver):
    """Use exact Driver invocation construction without initializing a journal writer."""
    def __init__(self,journal,*,author,reviewer,timeout_seconds):
        if identity(author.label)==identity(reviewer.label) or author.call is reviewer.call:
            raise TransportBlocked("separate worker labels required")
        if type(timeout_seconds) not in (int,float) or not 0<timeout_seconds<=120:
            raise TransportBlocked("invalid invocation timeout")
        self.journal=journal
        self.author,self.reviewer=author,reviewer
        self.timeout=timeout_seconds
        self.challenge_ids=None

    def _attempts(self):
        exists=self.journal.conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='worker_attempts'").fetchone()
        return super()._attempts() if exists else []

    def run(self,*args,**kwargs):
        raise TransportBlocked("offline preview cannot dispatch or mutate journal")


def preview(ledger_path, journal_path, *, expected_head, author_model, reviewer_model,
            author_label, reviewer_label, timeout_seconds=30):
    if not isinstance(expected_head,str) or not expected_head:
        raise TransportBlocked("externally pinned journal head required")
    with ExitStack() as stack:
        # Adapt existing read methods to private *in-memory*, query-only
        # snapshots, bypassing the on-disk Ledger/Journal schema constructors.
        ledger=Ledger.__new__(Ledger)
        ledger.conn=_memory_conn(ledger_path,rows=True)
        stack.callback(ledger.close)
        journal=Journal.__new__(Journal)
        journal.ledger=ledger
        journal.conn=_memory_conn(journal_path)
        stack.callback(journal.close)
        state=journal.state(expected_head=expected_head)
        if state["phase"] not in {"await_proposal","await_review"}:
            raise TransportBlocked("no pending invocation")
        author,reviewer=workers(journal,author_model=author_model,reviewer_model=reviewer_model,
                               author_label=author_label,reviewer_label=reviewer_label,authorize=None)
        driver=_PreviewDriver(journal,author=author,reviewer=reviewer,timeout_seconds=timeout_seconds)
        if any(r["outcome"]=="reserved" for r in driver.receipts()):
            raise TransportBlocked("unresolved invocation must be reconciled locally")
        internal=journal._replay()
        if identity(author_label)!=internal.author:
            raise TransportBlocked("preview author differs from snapshot author")
        inv=driver._invocation(internal)
        chosen=author if inv.role=="author" else reviewer
        return {"mode":"offline_consent_preview","local_snapshot_mode":"in_memory_query_only",
                "intent":chosen.call.consent_preview(inv),"provider_calls":0,"publication_eligible":False}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for field in ("ledger","journal"):
        p.add_argument("--"+field,type=Path,required=True)
    for field in ("expected-head","author-model","reviewer-model","author-label","reviewer-label"):
        p.add_argument("--"+field,required=True)
    p.add_argument("--timeout-seconds",type=int,default=30)
    a=p.parse_args()
    try:
        result=preview(a.ledger,a.journal,expected_head=a.expected_head,author_model=a.author_model,
                       reviewer_model=a.reviewer_model,author_label=a.author_label,
                       reviewer_label=a.reviewer_label,timeout_seconds=a.timeout_seconds)
    except Exception:
        p.exit(2,"Offline consent preview blocked. Verify local state and explicit model routes.\n")
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
