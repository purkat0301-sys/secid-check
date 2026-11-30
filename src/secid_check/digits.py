"""Check-digit algorithms for ISIN, CUSIP, SEDOL, LEI, GTIN/EAN and ISBN.

Each function is written from the public standard (ISO 6166, CUSIP, SEDOL,
ISO 17442 / ISO 7064 Mod 97-10, GS1, ISO 2108). None of the code is copied
from another library.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

Kind = str  # isin, cusip, sedol, lei, gtin, ean, isbn, isbn10, isbn13, auto

# ISO 3166-1 alpha-2 (snapshot from iso-codes, 2026-11-30) plus withdrawn AN/CS,
# user-assigned XK, and ANNA-used prefixes EU, XS, XA-XD, XF, QS, QT.
ISIN_PREFIXES: frozenset[str] = frozenset((
    "AD", "AE", "AF", "AG", "AI", "AL", "AM", "AN", "AO", "AQ", "AR", "AS", "AT", "AU", "AW", "AX",
    "AZ", "BA", "BB", "BD", "BE", "BF", "BG", "BH", "BI", "BJ", "BL", "BM", "BN", "BO", "BQ", "BR",
    "BS", "BT", "BV", "BW", "BY", "BZ", "CA", "CC", "CD", "CF", "CG", "CH", "CI", "CK", "CL", "CM",
    "CN", "CO", "CR", "CS", "CU", "CV", "CW", "CX", "CY", "CZ", "DE", "DJ", "DK", "DM", "DO", "DZ",
    "EC", "EE", "EG", "EH", "ER", "ES", "ET", "EU", "FI", "FJ", "FK", "FM", "FO", "FR", "GA", "GB",
    "GD", "GE", "GF", "GG", "GH", "GI", "GL", "GM", "GN", "GP", "GQ", "GR", "GS", "GT", "GU", "GW",
    "GY", "HK", "HM", "HN", "HR", "HT", "HU", "ID", "IE", "IL", "IM", "IN", "IO", "IQ", "IR", "IS",
    "IT", "JE", "JM", "JO", "JP", "KE", "KG", "KH", "KI", "KM", "KN", "KP", "KR", "KW", "KY", "KZ",
    "LA", "LB", "LC", "LI", "LK", "LR", "LS", "LT", "LU", "LV", "LY", "MA", "MC", "MD", "ME", "MF",
    "MG", "MH", "MK", "ML", "MM", "MN", "MO", "MP", "MQ", "MR", "MS", "MT", "MU", "MV", "MW", "MX",
    "MY", "MZ", "NA", "NC", "NE", "NF", "NG", "NI", "NL", "NO", "NP", "NR", "NU", "NZ", "OM", "PA",
    "PE", "PF", "PG", "PH", "PK", "PL", "PM", "PN", "PR", "PS", "PT", "PW", "PY", "QA", "QS", "QT",
    "RE", "RO", "RS", "RU", "RW", "SA", "SB", "SC", "SD", "SE", "SG", "SH", "SI", "SJ", "SK", "SL",
    "SM", "SN", "SO", "SR", "SS", "ST", "SV", "SX", "SY", "SZ", "TC", "TD", "TF", "TG", "TH", "TJ",
    "TK", "TL", "TM", "TN", "TO", "TR", "TT", "TV", "TW", "TZ", "UA", "UG", "UM", "US", "UY", "UZ",
    "VA", "VC", "VE", "VG", "VI", "VN", "VU", "WF", "WS", "XA", "XB", "XC", "XD", "XF", "XK", "XS",
    "YE", "YT", "ZA", "ZM", "ZW",
))



@dataclass(frozen=True)
class Result:
    raw: str
    compact: str
    kind: str
    ok: bool
    reason: str  # "ok", "bad-check", "bad-format", "bad-length", "empty", "unknown-kind"


def compact(s: str) -> str:
    return re.sub(r"[\s\-]", "", s).upper()


def _letter_value(ch: str) -> int:
    """A=10 ... Z=35."""
    return ord(ch) - 55  # 'A' is 65, 65-55=10


# ---- Luhn (used by ISIN after expanding letters) ----

def luhn_check_digit(digits: str) -> str:
    """Check digit so that appending it makes a valid Luhn string.

    Doubling starts at the right of the payload (which becomes the
    second-from-right once the check digit is added).
    """
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = int(ch)
        if i % 2 == 0:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return str((10 - (total % 10)) % 10)


def luhn_valid(digits: str) -> bool:
    if not digits.isdigit():
        return False
    return luhn_check_digit(digits[:-1]) == digits[-1]


def _expand_alnum(s: str) -> str:
    out: list[str] = []
    for ch in s:
        if ch.isdigit():
            out.append(ch)
        elif "A" <= ch <= "Z":
            out.append(str(_letter_value(ch)))
        else:
            raise ValueError(ch)
    return "".join(out)


# ---- ISIN (ISO 6166): 2-letter country, 9-char NSIN, 1 check digit ----

def isin_check_digit(body: str) -> str:
    return luhn_check_digit(_expand_alnum(body))


def check_isin(s: str) -> Result:
    c = compact(s)
    if c == "":
        return Result(s, c, "isin", False, "empty")
    if not re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}[0-9]", c):
        if re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}", c):
            return Result(s, c, "isin", False, "bad-length")
        return Result(s, c, "isin", False, "bad-format")
    if c[:2] not in ISIN_PREFIXES:
        return Result(s, c, "isin", False, "bad-format")
    if isin_check_digit(c[:-1]) != c[-1]:
        return Result(s, c, "isin", False, "bad-check")
    return Result(s, c, "isin", True, "ok")


# ---- CUSIP: 8 alphanumerics (plus * @ #) and 1 check digit ----

_CUSIP_EXTRA = {"*": 36, "@": 37, "#": 38}


def _cusip_val(ch: str) -> int:
    if ch.isdigit():
        return int(ch)
    if "A" <= ch <= "Z":
        return _letter_value(ch)
    if ch in _CUSIP_EXTRA:
        return _CUSIP_EXTRA[ch]
    raise ValueError(ch)


def cusip_check_digit(body: str) -> str:
    total = 0
    for i, ch in enumerate(body):
        n = _cusip_val(ch)
        # 1-based even positions (2, 4, 6, 8) are doubled
        if (i + 1) % 2 == 0:
            n *= 2
        total += n // 10 + n % 10
    return str((10 - (total % 10)) % 10)


def check_cusip(s: str) -> Result:
    c = compact(s)
    if c == "":
        return Result(s, c, "cusip", False, "empty")
    if not re.fullmatch(r"[A-Z0-9*@#]{9}", c):
        return Result(s, c, "cusip", False, "bad-format" if len(c) == 9 else "bad-length")
    try:
        digit = cusip_check_digit(c[:-1])
    except ValueError:
        return Result(s, c, "cusip", False, "bad-format")
    if not c[-1].isdigit() or digit != c[-1]:
        return Result(s, c, "cusip", False, "bad-check")
    return Result(s, c, "cusip", True, "ok")


# ---- SEDOL: 6 alphanumerics (no vowels) + 1 check digit, weights 1,3,1,7,3,9 ----

_SEDOL_WEIGHTS = (1, 3, 1, 7, 3, 9)
_SEDOL_VOWELS = set("AEIOU")


def sedol_check_digit(body: str) -> str:
    total = 0
    for ch, w in zip(body, _SEDOL_WEIGHTS):
        if ch.isdigit():
            v = int(ch)
        else:
            v = _letter_value(ch)
        total += v * w
    return str((10 - (total % 10)) % 10)


def check_sedol(s: str) -> Result:
    c = compact(s)
    if c == "":
        return Result(s, c, "sedol", False, "empty")
    if len(c) != 7:
        return Result(s, c, "sedol", False, "bad-length")
    if not re.fullmatch(r"[A-Z0-9]{7}", c) or any(ch in _SEDOL_VOWELS for ch in c[:-1]):
        return Result(s, c, "sedol", False, "bad-format")
    # Old SEDOLs are all digits; the later letter style starts with a letter, not a digit.
    if c[0].isdigit() and not c.isdigit():
        return Result(s, c, "sedol", False, "bad-format")
    if not c[-1].isdigit() or sedol_check_digit(c[:-1]) != c[-1]:
        return Result(s, c, "sedol", False, "bad-check")
    return Result(s, c, "sedol", True, "ok")


# ---- LEI (ISO 17442): 20 alphanumerics, last two digits, ISO 7064 Mod 97-10 ----

def _mod97(s: str) -> int:
    acc = 0
    for ch in s:
        if ch.isdigit():
            acc = (acc * 10 + int(ch)) % 97
        elif "A" <= ch <= "Z":
            v = _letter_value(ch)
            # 10-35 is always two decimal digits
            acc = (acc * 100 + v) % 97
        else:
            raise ValueError(ch)
    return acc


def lei_check_digits(body18: str) -> str:
    return f"{(98 - _mod97(body18 + '00')):02d}"


def check_lei(s: str) -> Result:
    c = compact(s)
    if c == "":
        return Result(s, c, "lei", False, "empty")
    if not re.fullmatch(r"[A-Z0-9]{18}[0-9]{2}", c):
        return Result(s, c, "lei", False, "bad-format" if len(c) == 20 else "bad-length")
    try:
        ok = _mod97(c) == 1
    except ValueError:
        return Result(s, c, "lei", False, "bad-format")
    if not ok:
        return Result(s, c, "lei", False, "bad-check")
    return Result(s, c, "lei", True, "ok")


# ---- GTIN / EAN (GS1): length 8, 12, 13 or 14, last digit is the check ----

def gtin_check_digit(body: str) -> str:
    # From the right of the payload, odd positions (1,3,5,...) are multiplied by 3
    total = 0
    for i, ch in enumerate(reversed(body)):
        n = int(ch)
        total += n * 3 if i % 2 == 0 else n
    return str((10 - (total % 10)) % 10)


def check_gtin(s: str, kind: str = "gtin") -> Result:
    c = compact(s)
    if c == "":
        return Result(s, c, kind, False, "empty")
    if not c.isdigit() or len(c) not in {8, 12, 13, 14}:
        return Result(s, c, kind, False, "bad-format" if not c.isdigit() else "bad-length")
    if gtin_check_digit(c[:-1]) != c[-1]:
        return Result(s, c, kind, False, "bad-check")
    return Result(s, c, kind, True, "ok")


# ---- ISBN-10 and ISBN-13 (ISO 2108). ISBN-13 is a GTIN-13 starting with 978/979. ----

def isbn10_check_digit(body: str) -> str:
    total = sum(int(ch) * (10 - i) for i, ch in enumerate(body))
    r = (11 - (total % 11)) % 11
    return "X" if r == 10 else str(r)


def check_isbn10(s: str) -> Result:
    c = compact(s)
    if c == "":
        return Result(s, c, "isbn10", False, "empty")
    if not re.fullmatch(r"[0-9]{9}[0-9X]", c):
        return Result(s, c, "isbn10", False, "bad-format" if len(c) == 10 else "bad-length")
    if isbn10_check_digit(c[:-1]) != c[-1]:
        return Result(s, c, "isbn10", False, "bad-check")
    return Result(s, c, "isbn10", True, "ok")


def check_isbn13(s: str) -> Result:
    r = check_gtin(s, kind="isbn13")
    if r.ok and not r.compact.startswith(("978", "979")):
        return Result(s, r.compact, "isbn13", False, "bad-format")
    return r


def check_isbn(s: str) -> Result:
    c = compact(s)
    if len(c) == 10:
        return check_isbn10(s)
    if len(c) == 13:
        return check_isbn13(s)
    if c == "":
        return Result(s, c, "isbn", False, "empty")
    return Result(s, c, "isbn", False, "bad-length")


CHECKERS = {
    "isin": check_isin,
    "cusip": check_cusip,
    "sedol": check_sedol,
    "lei": check_lei,
    "gtin": lambda s: check_gtin(s, "gtin"),
    "ean": lambda s: check_gtin(s, "ean"),
    "isbn": check_isbn,
    "isbn10": check_isbn10,
    "isbn13": check_isbn13,
}


def guess_kind(s: str) -> str | None:
    c = compact(s)
    if re.fullmatch(r"[A-Z]{2}[A-Z0-9]{9}[0-9]", c):
        return "isin"
    if re.fullmatch(r"[A-Z0-9]{18}[0-9]{2}", c):
        return "lei"
    if re.fullmatch(r"[0-9]{9}[0-9X]", c) and not c.isdigit():
        return "isbn10"
    # 9-char CUSIP vs 10-char ISBN-10 all digits: ISBN-10 is 10 chars
    if re.fullmatch(r"[A-Z0-9*@#]{9}", c) and not c.isdigit():
        # could be CUSIP or a 9-char typo; prefer CUSIP if it has letters
        return "cusip"
    if re.fullmatch(r"[0-9]{9}", c):
        return "cusip"
    if re.fullmatch(r"[A-Z0-9]{7}", c) and not any(ch in "AEIOU" for ch in c[:-1]):
        return "sedol"
    if c.isdigit() and len(c) in {8, 12, 14}:
        return "gtin"
    if c.isdigit() and len(c) == 13:
        return "isbn13" if c.startswith(("978", "979")) else "gtin"
    if len(c) == 10 and re.fullmatch(r"[0-9]{10}", c):
        # could be ISBN-10; try that first
        return "isbn10"
    return None


def check(s: str, kind: str | None = None) -> Result:
    if kind and kind not in CHECKERS and kind != "auto":
        return Result(s, compact(s), kind, False, "unknown-kind")
    k = kind if kind and kind != "auto" else guess_kind(s)
    if k is None:
        return Result(s, compact(s), "auto", False, "unknown-kind")
    return CHECKERS[k](s)
