from datetime import date

from guwenguanzhi.providers.demo import DemoMarketDataProvider
from guwenguanzhi.services.market_brief import MarketBriefService


async def test_demo_market_brief_is_evidence_backed() -> None:
    brief = await MarketBriefService(DemoMarketDataProvider()).build(date(2026, 7, 8))

    assert brief.market_date == date(2026, 7, 8)
    assert brief.securities == 4
    assert (brief.advancers, brief.decliners, brief.unchanged) == (2, 1, 1)
    assert len(brief.evidence) == brief.securities
    assert brief.leaders[0].symbol == "2454"
    assert brief.leaders[0].evidence_id in {item.evidence_id for item in brief.evidence}
    assert "不構成投資建議" in brief.disclaimer
