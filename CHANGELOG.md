# Changelog

## 0.1.0 - 2026-11-30

- Check digits for ISIN, CUSIP, SEDOL, LEI, GTIN/EAN and ISBN, as a single id or a CSV column.
- ISIN country prefixes checked against an ISO 3166-1 snapshot plus ANNA-used prefixes.
- `--type` / `--type-col`, `auto` guessing, `--format json`.
- Zero runtime dependencies. Compared with python-stdnum on 2003 identifiers (eval only, 0 disagreements). Tests and example outputs are checked on Python 3.10-3.13.
