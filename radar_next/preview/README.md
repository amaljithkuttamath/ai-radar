# Decision Desk / reader preview

Owner-requested competing concepts on the same archived Jan 1, 2027 edition.
Five independent assistant reviews converged on a **decision-first email +
evidence-first research desk**, with a deeper lab memo reserved for weekly work.

This is a manually composed static design fixture, **not** a model-generated
edition, new daily delivery, production website replacement, or proof that the
new ledger has authenticated the claims. Sources are linked to original paper
versions or first-party release information; claims remain attributed.
The JSON contains all story data and compact email fields as editorial inputs;
both HTML variants are generated from that same packet, not separate LLM writes.

## Run

```sh
cd radar_next/preview
python make_preview.py
# dist/index.html is the interactive website + email + critique; dist/email.html
# is the actual email-safe table/inline-Style HTML; dist/email.txt is the plain
# alternative. Serve dist via the environment's approved static preview tool.
```

### Reader-facing prototype decision

- Daily email: adopt artifact verification, test dual-speed routing, watch real
  access and serving constraints; optional repair-memory note. Exact limitations
  survive the short format.
- Website: decision queue, source inspector, filtering, quantified adverse result,
  follow-up vs new context, corrections desk, dated original edition links.
- Critique: clearly differentiate old digest defects from tested improvements;
  compare literal content presence and human reader-task accuracy separately.

### Actual test receipts

Original Jan 1 delivered email: 398 visible whitespace-counted words, 17 links,
five selection-score labels, zero numerical benchmark outcomes in its five main
stories. Scope caveats buried. OmniALE and SkyCUA already appeared Dec 31.
The ARM-FAT poisoning implication is unsupported; LEGO SAM Flash is trained
despite the training-free Chain-of-Disassembly method. The new manual email
fixture is 230 visible whitespace-counted words (~42% shorter), retains exact
OmniALE denominator and score, SkyCUA paired results including the adverse
benchmark and model-time restriction, beta vs base/access, source links,
clear follow-up labels and coverage warning; these are observed content
differences, not model, reader speed or taste metrics.

Preview is owner-private at
https://radar-next-decision-desk.akuttama.chatgpt.site.
Local rendered desktop at 1363px CSS: tested decision filter, source inspector
selection, all three modes, and loaded original email HTML in preview.
Phone-width email frame at 388px verified content rendered and no outer
horizontal overflow. Not a native iOS Gmail test, 320px whole-site test,
keyboard-complete test, actual-send test, or independently timed reader trial.
No public production deployment or email send occurred.

Next: contract actual model decision packets onto source-versioned ledger
evidence and independent review, render from those validated packets, and
measure same-input time-to-correct-answer and factual gates plus blind taste.

### Second-edition gate (January 2, 2027)

The original renderer at 23195db was an edition-specific mock-up: removing SERG
from a packet reproduced a real `StopIteration`, and the web banner, title,
filter totals and SkyCUA chart were tied to Jan 1 constants. This revision adds
a versioned reader contract (`packet.py`), shared canonical collection/date
display, explicit primary/compact card roles, source-bound typed comparisons
and derived charts/ratios, source-validated absolute HTTPS links in both email
parts, and generic edition-specific critique/trail. Cards are emitted in packet
order across both HTML artifacts and plain text. A missing/empty decision
packet is a visible non-sendable preview, never a recycled headline.
The original Jan 1 design fixture remains available at commit 23195db; its
claims were migrated without creating a new research claim. Quantitative
comparison labels now distinguish fractional credit on OSWorld from completion
on WebGames; model-time ratio is rounded and computed from the paired values.

Automated regression: a clearly synthetic Feb 3, 2031 packet (different date,
17 observations, changed metrics under reused story ID, no SERG) renders all three
surfaces, computes 41.2→48.3 and 50→37% bars with +7.10/−13 pp, and ~2× from
80→40s. None contains stale Jan 1 counts, headline, story metrics or source links.
An empty/degraded packet renders honest zero-card status; invalid relative URLs
and comparison sources not attached to the card are refused. These are renderer
contract tests, not evidence validation, held-out research selection, author
identity, human preferences or generated-output quality. No production/public
website update or email send occurred; the private Jan 1 site is still its
manually composed, visibly labeled preview.

Next: version the actual evidence-backed decision-packet builder and reserve a
fresh unseen dated corpus for a genuinely held-out artifact comparison.
