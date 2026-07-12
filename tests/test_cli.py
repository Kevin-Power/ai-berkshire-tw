import json
from pathlib import Path

from guwenguanzhi.cli import main, parser


def test_check_config() -> None:
    assert main(["check-config"]) == 0


def test_demo_brief_can_be_written(tmp_path: Path) -> None:
    output = tmp_path / "brief.json"

    assert main(["demo-brief", "--as-of", "2026-07-08", "--output", str(output)]) == 0

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["market_date"] == "2026-07-08"
    assert payload["provider"] == "demo"


def test_parser_builds_named_program() -> None:
    assert parser().prog == "gwi"


def test_init_db_uses_configured_sqlite(monkeypatch: object, tmp_path: Path) -> None:
    database = tmp_path / "cli.db"
    monkeypatch.setenv("GWI_DATABASE_URL", f"sqlite:///{database.as_posix()}")  # type: ignore[attr-defined]

    assert main(["init-db"]) == 0
    assert database.exists()
