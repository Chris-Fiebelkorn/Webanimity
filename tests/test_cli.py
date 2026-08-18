from pathlib import Path

from tentacles.cli import main


def test_cli_demo_list_and_unread(tmp_path: Path, capsys):
    db = tmp_path / "t.db"
    assert main(["--db", str(db), "demo"]) == 0
    assert main(["--db", str(db), "list"]) == 0
    listed = capsys.readouterr().out
    assert "Example News" in listed
    assert "Deep Sea Dispatch" in listed

    assert main(["--db", str(db), "unread"]) == 0
    unread = capsys.readouterr().out
    assert "Bioluminescence" in unread or "Octopuses" in unread


def test_cli_sources(capsys):
    assert main(["sources"]) == 0
    out = capsys.readouterr().out
    assert "rss" in out
    assert "youtube" in out


def test_cli_rejects_missing_subscription(tmp_path: Path, capsys):
    db = tmp_path / "t.db"
    assert main(["--db", str(db), "unsubscribe", "99"]) == 1
    err = capsys.readouterr().err
    assert "No subscription" in err
