from datetime import datetime
from zoneinfo import ZoneInfo

from guwenguanzhi.evidence import quote_evidence
from guwenguanzhi.providers.demo import DemoMarketDataProvider


async def test_evidence_id_is_deterministic_and_content_addressed() -> None:
    quote = (await DemoMarketDataProvider().daily_quotes())[0]
    available_at = datetime(2026, 7, 8, 14, tzinfo=ZoneInfo("Asia/Taipei"))

    first = quote_evidence(quote, available_at=available_at)
    second = quote_evidence(quote, available_at=available_at)

    assert first == second
    assert first.evidence_id.startswith("ev_")
    assert first.subject == "TWSE:2330"
