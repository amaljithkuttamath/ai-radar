"""Synthetic byte-offset/budget policy, not a full Radar receipt validator."""

from itertools import product
import sys

MAX = 2**64 - 1


def classify(source_len: int, start: int, end: int, used: int, cap: int) -> int:
    if used > cap:
        return 3
    if start >= end or end > source_len:
        return 1
    if end - start > cap - used:
        return 2
    return 0


def workload(n: int = 1_000_000) -> int:
    total = 0
    for i in range(n):
        lane = i % 521
        start = (i % 109) * 3
        end = (i % 127) * 4
        used = (i % 113) * 5
        cap = (i % 137) * 4
        total += classify(lane, start, end, used, cap)
    return total


def oracle(source_len: int, start: int, end: int, used: int, cap: int) -> int:
    # Python arbitrary precision; independently expresses additive invariant.
    if used > cap:
        return 3
    if not (0 <= start < end <= source_len):
        return 1
    return 0 if used + end - start <= cap else 2


def run_tests() -> int:
    count = 0
    for values in product(range(9), repeat=5):
        assert classify(*values) == oracle(*values), values
        count += 1
    for values in product((0, 1, MAX - 1, MAX), repeat=5):
        assert classify(*values) == oracle(*values), values
        count += 1
    return count


if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        print(f"PASS {run_tests()} synthetic oracle cases")
    elif not sys.argv[1:]:
        print(workload())
    else:
        raise SystemExit("usage: reference.py [--test]")
