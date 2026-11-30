import json
from pathlib import Path

from secid_check.cli import main

EX = Path(__file__).resolve().parents[1] / "examples"


def test_id_ok(capsys):
    assert main(["id", "US00AAAA0004"]) == 0
    assert "ok" in capsys.readouterr().out


def test_id_bad():
    assert main(["id", "US00AAAA0005"]) == 1


def test_id_json(capsys):
    assert main(["id", "978-0-306-40615-7", "--type", "isbn", "--format", "json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["ok"] is True
    assert data["kind"] == "isbn13"


def test_csv_clean():
    assert main(["csv", str(EX / "ids-clean.csv"), "--type-col", "type"]) == 0


def test_csv_messy(capsys):
    assert main(["csv", str(EX / "ids.csv"), "--type-col", "type"]) == 1
    out = capsys.readouterr().out
    assert "error" in out
    assert "bad-check" in out or "bad-length" in out


def test_csv_json(capsys):
    assert main(["csv", str(EX / "ids.csv"), "--type-col", "type", "--format", "json"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data["ok"] >= 6
    assert data["errors"] >= 2


def test_missing():
    assert main(["csv", "/no/ids.csv"]) == 2
