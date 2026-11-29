from knowledge_base.cli import main


def test_add_and_list(tmp_path, monkeypatch, capsys):
    db = str(tmp_path / "cli.db")
    monkeypatch.setattr("sys.argv", ["pkb", "--db", db, "add", "First", "--text", "hello world"])
    assert main() == 0
    monkeypatch.setattr("sys.argv", ["pkb", "--db", db, "list"])
    assert main() == 0
    assert "First" in capsys.readouterr().out
