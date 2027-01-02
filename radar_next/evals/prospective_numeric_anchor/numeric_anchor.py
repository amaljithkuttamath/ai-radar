"""Synthetic-tested exact lexical numeric anchor candidate; no actual gold/IO."""

from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

MAX_RECORD_BYTES = 2_000_000
MAX_DEPTH = 48
MAX_NODES = 100_000
MAX_NUMERIC_TOKEN = 256
NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")
KEY = re.compile(r"[A-Za-z0-9_-]{1,128}")
HASH = re.compile(r"[a-f0-9]{64}")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(b):
    return hashlib.sha256(b).hexdigest()


@dataclass(frozen=True)
class NumericToken:
    path: tuple
    start: int
    end: int
    lexical_value: str
    decimal_value: Decimal
    locked_json_value: int | float


class Parser:
    """Strict JSON lexer/parser, code-point offsets into original decoded text."""

    def __init__(self, raw):
        require(type(raw) is bytes and 0 < len(raw) <= MAX_RECORD_BYTES, "raw record budget")
        self.text = raw.decode("utf-8", errors="strict")
        # Conservative: UTF-8 BOM/UTF-16 encodings unsupported for anchors.
        require(not self.text.startswith("\ufeff"), "unsupported JSON BOM")
        self.i = 0
        self.nodes = 0
        self.numbers = {}

    def ws(self):
        while self.i < len(self.text) and self.text[self.i] in " \r\n\t":
            self.i += 1

    def string(self):
        require(self.i < len(self.text) and self.text[self.i] == '"', "JSON string expected")
        try:
            value, end = json.decoder.scanstring(self.text, self.i + 1, True)
        except (ValueError, UnicodeError) as exc:
            raise ValueError("invalid JSON string") from exc
        # Reject escaped lone surrogates rather than ambiguous UTF-8 field keys.
        value.encode("utf-8", errors="strict")
        self.i = end
        return value

    def consume(self, ch):
        self.ws()
        if self.i < len(self.text) and self.text[self.i] == ch:
            self.i += 1
            return True
        return False

    def node(self, path=(), depth=0):
        self.nodes += 1
        require(depth <= MAX_DEPTH and self.nodes <= MAX_NODES, "JSON complexity budget")
        self.ws()
        require(self.i < len(self.text), "truncated JSON")
        ch = self.text[self.i]
        if ch == "{":
            self.i += 1
            keys = set()
            if self.consume("}"):
                return
            while True:
                self.ws()
                key = self.string()
                require(key not in keys, "duplicate decoded JSON key")
                keys.add(key)
                require(self.consume(":"), "missing object separator")
                self.node((*path, key), depth + 1)
                if self.consume("}"):
                    return
                require(self.consume(","), "missing object delimiter")
        elif ch == "[":
            self.i += 1
            if self.consume("]"):
                return
            pos = 0
            while True:
                self.node((*path, pos), depth + 1)
                pos += 1
                if self.consume("]"):
                    return
                require(self.consume(","), "missing array delimiter")
        elif ch == '"':
            self.string()
        elif ch in "tfn":
            literal = {"t": "true", "f": "false", "n": "null"}[ch]
            require(self.text.startswith(literal, self.i), "invalid JSON literal")
            self.i += len(literal)
        else:
            match = NUMBER.match(self.text, self.i)
            require(match is not None, "invalid JSON token")
            lex = match.group()
            require(len(lex) <= MAX_NUMERIC_TOKEN, "numeric token budget")
            try:
                decimal = Decimal(lex)
                ordinary = json.loads(lex)
            except (ValueError, InvalidOperation, OverflowError) as exc:
                raise ValueError("invalid numeric token") from exc
            require(
                decimal.is_finite()
                and abs(decimal.as_tuple().exponent) <= 10_000
                and type(ordinary) in (int, float)
                and (type(ordinary) is int or math.isfinite(ordinary)),
                "nonfinite or exponent-budget numeric token",
            )
            start = self.i
            self.i = match.end()
            # JSON numbers found in arrays are intentionally not addressable by
            # this supplemental object-only signals.* path format.
            if len(path) >= 2 and path[0] == "signals" and all(isinstance(k, str) for k in path):
                require(path not in self.numbers, "ambiguous numeric path")
                self.numbers[path] = NumericToken(path, start, self.i, lex, decimal, ordinary)

    def parse(self):
        self.ws()
        require(
            self.i < len(self.text) and self.text[self.i] == "{",
            "record must be JSON object",
        )
        self.node()
        self.ws()
        require(self.i == len(self.text), "trailing JSON bytes")
        return self.numbers


def verify_numeric_anchor(raw_record_utf8, verified_record_sha, anchor):
    """Rebind stored exact UTF-8 bytes to already verified archive record SHA.

    Caller must first establish exact archived member and observation/membership
    identity. This function accepts neither a reserialization nor source authenticity.
    """
    require(isinstance(raw_record_utf8, str), "exact ledger raw_json text required")
    raw = raw_record_utf8.encode("utf-8", errors="strict")
    require(
        isinstance(verified_record_sha, str)
        and HASH.fullmatch(verified_record_sha)
        and sha(raw) == verified_record_sha,
        "archive record bytes not reconstituted exactly",
    )
    require(
        set(anchor)
        == {
            "source_field",
            "numeric_field_path",
            "field_sha",
            "offset_start",
            "offset_end",
            "text",
            "excerpt_sha",
        },
        "unsupported supplemental numeric anchor schema",
    )
    path = anchor["numeric_field_path"]
    require(
        anchor["source_field"] == "$raw_record_utf8"
        and anchor["field_sha"] == verified_record_sha
        and isinstance(path, list)
        and 2 <= len(path) <= MAX_DEPTH
        and path[0] == "signals"
        and all(isinstance(x, str) and KEY.fullmatch(x) for x in path),
        "numeric field path unsupported",
    )
    tokens = Parser(raw).parse()
    token = tokens.get(tuple(path))
    require(token is not None, "field not an exact object-member JSON number")
    require(
        type(anchor["offset_start"]) is int
        and type(anchor["offset_end"]) is int
        and (anchor["offset_start"], anchor["offset_end"]) == (token.start, token.end)
        and anchor["text"] == token.lexical_value
        and sha(token.lexical_value.encode()) == anchor["excerpt_sha"],
        "numeric token offset/hash mismatch",
    )
    return token


def require_differing_pair(old_observation, new_observation, old, new):
    """Compare already-verified tokens; not an identity or custody validator.

    Preconditions: caller independently pins both exact archive records and
    memberships, proves past/current observations refer to the same roster
    item, and obtains both tokens from verify_numeric_anchor on those exact
    bytes. NumericToken is a forgeable data object; no same-item, membership,
    issuer or token provenance proof occurs here. Only distinct IDs, same
    token path and differing Decimal/locked-parser values are checked.
    """
    require(
        isinstance(old_observation, str)
        and isinstance(new_observation, str)
        and old_observation != new_observation,
        "history needs distinct observations",
    )
    require(
        type(old) is NumericToken and type(new) is NumericToken and old.path == new.path,
        "paired exact numeric field required",
    )
    require(
        old.decimal_value != new.decimal_value and old.locked_json_value != new.locked_json_value,
        "no differing numeric value under locked sampler semantics",
    )
    return True
