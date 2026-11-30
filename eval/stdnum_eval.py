#!/usr/bin/env python3
"""Compare secid-check with python-stdnum on random and known identifiers.

python-stdnum is an eval oracle only; it is not a runtime dependency.
Run: python eval/stdnum_eval.py
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from secid_check.digits import (
    check_cusip, check_gtin, check_isin, check_isbn, check_lei, check_sedol,
    cusip_check_digit, gtin_check_digit, isin_check_digit, isbn10_check_digit,
    lei_check_digits, sedol_check_digit,
)

try:
    from stdnum import cusip as st_cusip
    from stdnum import ean as st_ean
    from stdnum import isin as st_isin
    from stdnum import isbn as st_isbn
    from stdnum import lei as st_lei
    import stdnum.gb.sedol as st_sedol
except ImportError:
    print("python-stdnum is not installed; pip install python-stdnum to run this eval")
    sys.exit(2)


def rand_body(rng: random.Random, alphabet: str, n: int) -> str:
    return "".join(rng.choice(alphabet) for _ in range(n))


def main() -> int:
    rng = random.Random(20261130)
    rows = []

    def add(kind, raw, ours, theirs):
        rows.append((kind, raw, ours, theirs, ours == theirs))

    # known examples
    add("isbn13", "9780306406157", check_isbn("9780306406157").ok, st_isbn.is_valid("9780306406157"))
    add("isbn10", "0306406152", check_isbn("0306406152").ok, st_isbn.is_valid("0306406152"))
    add("ean", "4006381333931", check_gtin("4006381333931").ok, st_ean.is_valid("4006381333931"))

    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    no_vowels = "BCDFGHJKLMNPQRSTVWXYZ"
    alnum = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    digits = "0123456789"

    for _ in range(400):
        # ISIN: 2 letters + 9 alnum + check
        prefixes = ("US", "GB", "DE", "FR", "JP", "CN", "KZ", "XS", "EU", "HK", "AU", "CA")
        body = rng.choice(prefixes) + rand_body(rng, alnum, 9)
        ident = body + isin_check_digit(body)
        if rng.random() < 0.3:
            ident = ident[:-1] + str((int(ident[-1]) + 1) % 10)
        add("isin", ident, check_isin(ident).ok, st_isin.is_valid(ident))

        body = rand_body(rng, "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ", 8)
        ident = body + cusip_check_digit(body)
        if rng.random() < 0.3:
            ident = ident[:-1] + str((int(ident[-1]) + 1) % 10)
        add("cusip", ident, check_cusip(ident).ok, st_cusip.is_valid(ident))

        if rng.random() < 0.5:
            body = rand_body(rng, digits, 6)
        else:
            body = rng.choice(no_vowels) + rand_body(rng, no_vowels + digits, 5)
        ident = body + sedol_check_digit(body)
        if rng.random() < 0.3:
            ident = ident[:-1] + str((int(ident[-1]) + 1) % 10)
        add("sedol", ident, check_sedol(ident).ok, st_sedol.is_valid(ident))

        body = rand_body(rng, alnum, 18)
        ident = body + lei_check_digits(body)
        if rng.random() < 0.3:
            ident = ident[:-1] + str((int(ident[-1]) + 1) % 10)
        add("lei", ident, check_lei(ident).ok, st_lei.is_valid(ident))

        n = rng.choice((7, 11, 12, 13))
        body = rand_body(rng, digits, n)
        ident = body + gtin_check_digit(body)
        if rng.random() < 0.3:
            ident = ident[:-1] + str((int(ident[-1]) + 1) % 10)
        add("gtin", ident, check_gtin(ident).ok, st_ean.is_valid(ident))

    disagree = [r for r in rows if not r[4]]
    print(f"compared {len(rows)} identifiers; disagreements: {len(disagree)}")
    for kind, raw, ours, theirs, ok in disagree[:20]:
        print(f"  {kind} {raw}: secid-check={ours} stdnum={theirs}")
    return 1 if disagree else 0


if __name__ == "__main__":
    raise SystemExit(main())
