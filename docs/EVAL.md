# How secid-check was checked

Two layers:

1. **Unit tests and example files**, run in CI on Python 3.10-3.13. These include the classic ISBN check-digit worked examples `0-306-40615-2` and `978-0-306-40615-7`, fictional but correctly numbered ISIN/CUSIP/SEDOL/LEI/GTIN values, hyphenated input, unknown ISIN prefixes, and SEDOL format rules (no vowels; no letter-body that starts with a digit).
2. **An independent oracle**, [python-stdnum](https://arthurdejong.org/python-stdnum/) 2.2, used only in `eval/stdnum_eval.py`. That script is not a CI job and python-stdnum is not a runtime dependency. None of its source is copied into this repository. On 2026-11-30 it compared 2003 identifiers (known examples plus randomly generated valid and invalid ISIN, CUSIP, SEDOL, LEI and GTIN values, seed 20261130). Disagreements: **0**. The saved output is [eval-output.txt](eval-output.txt).

A first eval run, before ISIN prefix and SEDOL style rules were added, disagreed on identifiers that python-stdnum rejects for format (unknown ISIN country prefixes, and mixed letter/digit SEDOLs that start with a digit). Those rules were then implemented from the public format descriptions, not from python-stdnum's source, and the eval was repeated.

This still does not prove that an identifier has been issued.
