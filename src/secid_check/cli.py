"""Command line for secid-check."""
from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path

from . import __version__
from .digits import CHECKERS, Result, check


def _open(path: Path) -> io.StringIO:
    data = path.read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return io.StringIO(data.decode("utf-16"))
    return io.StringIO(data.decode("utf-8-sig"))


def _col(headers: list[str], aliases: tuple[str, ...], explicit: str | None) -> str | None:
    lower = {h.lower().strip().replace(" ", "_"): h for h in headers}
    if explicit:
        return lower.get(explicit.lower().replace(" ", "_")) if explicit not in headers else explicit
    for a in aliases:
        if a in lower:
            return lower[a]
    return None


def _print_result(r: Result, loc: str = "") -> None:
    prefix = f"{loc}: " if loc else ""
    status = "ok" if r.ok else r.reason
    print(f"{prefix}{r.kind}: {r.raw} -> {status}")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="secid-check",
        description="Check digits for ISIN, CUSIP, SEDOL, LEI, GTIN/EAN and ISBN.",
    )
    p.add_argument("--version", action="version", version=f"secid-check {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    i = sub.add_parser("id", help="check one identifier")
    i.add_argument("value")
    i.add_argument("--type", dest="kind", default="auto", choices=["auto", *CHECKERS])
    i.add_argument("--format", choices=("text", "json"), default="text")

    c = sub.add_parser("csv", help="check a column of identifiers")
    c.add_argument("file")
    c.add_argument("--col", help="column of identifiers (default: id, identifier, isin, cusip, sedol, lei, gtin, ean, isbn, code)")
    c.add_argument("--type-col", help="column that names the type per row")
    c.add_argument("--type", dest="kind", default="auto", choices=["auto", *CHECKERS])
    c.add_argument("--format", choices=("text", "json"), default="text")

    a = p.parse_args(argv)
    if a.cmd == "id":
        r = check(a.value, None if a.kind == "auto" else a.kind)
        if a.format == "json":
            json.dump(r.__dict__, sys.stdout, indent=2)
            sys.stdout.write("\n")
        else:
            _print_result(r)
        return 0 if r.ok else 1

    path = Path(a.file)
    try:
        with _open(path) as fh:
            reader = csv.DictReader(fh)
            if not reader.fieldnames:
                raise ValueError(f"{path}: no header row")
            headers = list(reader.fieldnames)
            col = _col(
                headers,
                ("id", "identifier", "isin", "cusip", "sedol", "lei", "gtin", "ean", "isbn", "code", "value"),
                a.col,
            )
            type_col = _col(headers, ("type", "kind", "id_type", "scheme"), a.type_col)
            if col is None:
                raise ValueError(f"{path}: no identifier column (use --col)")
            rows: list[Result] = []
            locs: list[str] = []
            for n, rec in enumerate(reader, start=1):
                raw = rec.get(col) or ""
                kind = a.kind
                if type_col and (rec.get(type_col) or "").strip():
                    kind = (rec.get(type_col) or "").strip().lower()
                rows.append(check(raw, None if kind == "auto" else kind))
                locs.append(f"row {n}")
    except (OSError, ValueError, UnicodeDecodeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    bad = [r for r in rows if not r.ok]
    if a.format == "json":
        json.dump(
            {"rows": len(rows), "ok": len(rows) - len(bad), "errors": len(bad), "results": [r.__dict__ for r in rows]},
            sys.stdout,
            indent=2,
        )
        sys.stdout.write("\n")
    else:
        print(f"{len(rows)} id(s): {len(rows) - len(bad)} ok, {len(bad)} error(s)")
        for loc, r in zip(locs, rows):
            if not r.ok:
                _print_result(r, loc)
    return 1 if bad else 0
