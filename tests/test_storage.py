from datetime import date

from guwenguanzhi.providers.demo import DemoMarketDataProvider
from guwenguanzhi.services import MarketBriefService
from guwenguanzhi.services.stock_research import StockResearchService
from guwenguanzhi.storage import Database, RunRepository
from guwenguanzhi.storage.database import normalize_database_url


def test_render_postgres_url_uses_psycopg_driver() -> None:
    assert normalize_database_url("postgresql://host/db") == "postgresql+psycopg://host/db"
    assert normalize_database_url("postgres://host/db") == "postgresql+psycopg://host/db"
    assert normalize_database_url("sqlite:///:memory:") == "sqlite:///:memory:"


async def test_market_brief_round_trips_through_database() -> None:
    database = Database("sqlite:///:memory:")
    database.create_schema()
    repository = RunRepository(database)
    brief = await MarketBriefService(DemoMarketDataProvider()).build(date(2026, 7, 8))

    repository.save_market_brief(brief)
    research = await StockResearchService(DemoMarketDataProvider()).build("2330", date(2026, 7, 8))
    repository.save_stock_research(research)

    assert repository.latest_market_brief() == brief
    assert repository.latest_stock_research("2330") == research
    assert repository.latest_stock_research("9999") is None
    assert database.ready()
    database.engine.dispose()
