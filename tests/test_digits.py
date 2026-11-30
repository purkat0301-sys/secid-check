from secid_check.digits import (
    check, check_cusip, check_gtin, check_isin, check_isbn, check_lei, check_sedol,
    compact,
)

ISIN = "US00AAAA0004"
CUSIP = "00000A008"
SEDOL = "B000009"
LEI = "000000AAAAAAAAAAAA55"
GTIN13 = "0000000000000"
GTIN8 = "12345670"
ISBN10 = "0306406152"
ISBN13 = "9780306406157"


def test_known_isbn_examples():
    # Classic worked examples for the ISBN check-digit (ISO 2108).
    assert check_isbn("0-306-40615-2").ok
    assert check_isbn("978-0-306-40615-7").ok
    assert check_isbn("9780306406157").compact == "9780306406157"
    assert not check_isbn("9780306406158").ok
    assert check_isbn("9780306406158").reason == "bad-check"


def test_fictional_valid():
    assert check_isin(ISIN).ok
    assert check_cusip(CUSIP).ok
    assert check_sedol(SEDOL).ok
    assert check_lei(LEI).ok
    assert check_gtin(GTIN13).ok
    assert check_gtin(GTIN8).ok
    assert check_isbn(ISBN10).ok
    assert check_isbn(ISBN13).ok


def test_hyphens_and_spaces():
    assert check_isin("US-00-AAAA-0004").ok
    assert check("  978 0306406157  ", "isbn").ok


def test_bad_check_and_format():
    assert check_isin("US00AAAA0005").reason == "bad-check"
    assert check_isin("US00AAAA000").reason == "bad-length"
    assert check_lei("00").reason == "bad-length"
    assert check_sedol("AEIOU12").reason == "bad-format"
    assert check("ZZZ", "banana").reason == "unknown-kind"


def test_auto_guess():
    assert check(ISIN, "auto").kind == "isin" and check(ISIN).ok
    assert check(LEI).kind == "lei" and check(LEI).ok
    assert check(ISBN13).kind == "isbn13" and check(ISBN13).ok
    assert check(GTIN8).kind == "gtin" and check(GTIN8).ok


def test_empty():
    assert check("", "isin").reason == "empty"


def test_compact():
    assert compact("us 00") == "US00"


def test_isin_unknown_prefix():
    # Check digit may be fine; prefix is not an ISO / ANNA code.
    r = check_isin("SP4ZKX82GUE8")
    assert not r.ok and r.reason == "bad-format"


def test_sedol_mixed_starting_digit():
    assert check_sedol("4NJHD66").reason == "bad-format"
    assert check_sedol("0263494").ok
