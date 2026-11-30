> **Need to check a column of ISINs, CUSIPs, SEDOLs, LEIs, GTINs or ISBNs? Start here.**
> secid-check verifies the public check-digit (and, for ISIN, the country prefix) of each identifier, one value or a CSV column at a time. It does not look any of them up in a registry.

<div align="center">

# secid-check

**Do these security and product identifiers have valid check digits?**

[![CI](https://github.com/purkat0301-sys/secid-check/actions/workflows/ci.yml/badge.svg)](https://github.com/purkat0301-sys/secid-check/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB.svg)](pyproject.toml)
[![Dependencies: 0](https://img.shields.io/badge/dependencies-0-brightgreen.svg)](pyproject.toml)

<img src="docs/csv.svg" alt="secid-check csv reporting a bad ISIN check digit and a truncated code, on a made-up file that also contains valid fictional identifiers" width="900">

<sub>Real output on the fictional file in <a href="examples">examples/</a>. Made with <a href="https://github.com/purkat0301-sys/readme-shots">readme-shots</a>.</sub>

</div>

---

## Why

A mistyped ISIN or GTIN often still *looks* like an identifier. The check digit is there to catch that typo before the row is loaded into a ledger, a product catalogue or a customs file. secid-check is a local CLI for that test. A passing check digit does **not** mean the identifier has been issued, is listed, or belongs to the instrument you think it does.

## Quick start

```bash
pip install git+https://github.com/purkat0301-sys/secid-check

secid-check id US00AAAA0004
secid-check csv ids.csv --type-col type
```

`--type` (or a `type` column) can be `isin`, `cusip`, `sedol`, `lei`, `gtin`, `ean`, `isbn`, `isbn10`, `isbn13`, or `auto` (the default). Hyphens and spaces are ignored.

The identifiers in the examples are fictional, except for the well-known ISBN check-digit worked example `978-0-306-40615-7` / `0-306-40615-2`.

## What it checks

| Type | Algorithm (public standards) |
|---|---|
| `isin` | ISO 6166: two-letter prefix, nine-character NSIN, Luhn check digit on the letter-expanded body. The prefix must be an ISO 3166-1 alpha-2 code (snapshot, 2026-11-30) or one of the ANNA-used prefixes `EU`, `XS`, `XA`–`XD`, `XF`, `QS`, `QT`, plus withdrawn `AN`/`CS` and user-assigned `XK`. |
| `cusip` | 8 characters plus a check digit, with letters and `* @ #`, even positions doubled. |
| `sedol` | 6 characters plus a check digit, weights 1,3,1,7,3,9; no vowels; old codes are all digits, newer ones start with a letter. |
| `lei` | ISO 17442: 20 characters, ISO 7064 Mod 97-10 (the whole number modulo 97 is 1). |
| `gtin` / `ean` | GS1 check digit, length 8, 12, 13 or 14. |
| `isbn` / `isbn10` / `isbn13` | ISO 2108. ISBN-13 is a GTIN-13 that starts with 978 or 979. |

`--format json` is available. Exit codes: `0` all ok, `1` one or more bad identifiers, `2` usage or read error.

## Use it in CI

```yaml
- run: pip install git+https://github.com/purkat0301-sys/secid-check
- run: secid-check csv ids.csv --type-col type
```

## Limitations

- A valid check digit is not a registry lookup. Stolen, unissued or mistyped-but-accidentally-valid codes will pass.
- The ISIN prefix list is a dated snapshot, not a live ISO or ANNA feed. New country codes will need a release.
- CUSIP and SEDOL also have issuance rules this tool does not enforce beyond format and the check digit.
- Tested against [python-stdnum](https://arthurdejong.org/python-stdnum/) as an **eval oracle only** (see [docs/EVAL.md](docs/EVAL.md)). python-stdnum is not a runtime dependency and none of its code is bundled.

## Compared with other options

[python-stdnum](https://arthurdejong.org/python-stdnum/) is the usual library for these algorithms in Python, and this project's eval compares against it. secid-check is a zero-dependency CLI and CSV checker. Many per-type calculators exist for a single scheme (GTIN, IBAN, and so on); this one covers the identifiers that show up together on a securities or product file.

## Develop

```bash
python -m pip install -r requirements-dev.txt -e .
python -m pytest
# optional oracle, not used in CI:
python -m pip install python-stdnum
python eval/stdnum_eval.py
```

Dependencies are pinned in `requirements-dev.txt`, and the workflow actions are pinned to commit SHAs. Plan: [ROADMAP.md](ROADMAP.md). Changes: [CHANGELOG.md](CHANGELOG.md). How it was checked: [docs/EVAL.md](docs/EVAL.md).

## License

MIT, see [LICENSE](LICENSE).
