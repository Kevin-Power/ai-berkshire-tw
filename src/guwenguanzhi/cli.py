import argparse
import asyncio
from datetime import date
from pathlib import Path

from guwenguanzhi.config import Settings
from guwenguanzhi.providers import DemoMarketDataProvider, ProviderError
from guwenguanzhi.providers.factory import build_provider
from guwenguanzhi.services import MarketBriefService
from guwenguanzhi.storage import Database, RunRepository


def parser() -> argparse.ArgumentParser:
    command_parser = argparse.ArgumentParser(prog="gwi")
    subcommands = command_parser.add_subparsers(dest="command", required=True)
    demo = subcommands.add_parser("demo-brief", help="Generate a deterministic demo brief")
    demo.add_argument("--as-of", type=date.fromisoformat, default=None)
    demo.add_argument("--output", type=Path, default=None)
    subcommands.add_parser("check-config", help="Validate runtime configuration")
    subcommands.add_parser("init-db", help="Create the configured database schema")
    subcommands.add_parser("collect-market-brief", help="Collect and persist the latest brief")
    return command_parser


async def _demo_brief(as_of: date | None, output: Path | None) -> int:
    brief = await MarketBriefService(DemoMarketDataProvider()).build(as_of)
    content = brief.model_dump_json(indent=2)
    if output:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(content + "\n", encoding="utf-8")
    else:
        print(content)
    return 0


async def _collect_market_brief(settings: Settings) -> int:
    database = Database(settings.database_url)
    try:
        database.create_schema()
        brief = await MarketBriefService(build_provider(settings)).build()
        RunRepository(database).save_market_brief(brief)
        print(
            f"saved {brief.run_id}: provider={brief.provider}, "
            f"market_date={brief.market_date}, securities={brief.securities}"
        )
    except ProviderError as exc:
        print(f"market brief collection failed: {exc}")
        return 1
    finally:
        database.engine.dispose()
    return 0


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if args.command == "check-config":
        settings = Settings()
        print(
            "configuration ok: "
            f"environment={settings.environment}, provider={settings.data_provider}"
        )
        return 0
    if args.command == "init-db":
        settings = Settings()
        database = Database(settings.database_url)
        database.create_schema()
        database.engine.dispose()
        print("database schema is ready")
        return 0
    if args.command == "collect-market-brief":
        return asyncio.run(_collect_market_brief(Settings()))
    if args.command == "demo-brief":
        return asyncio.run(_demo_brief(args.as_of, args.output))
    return 2
