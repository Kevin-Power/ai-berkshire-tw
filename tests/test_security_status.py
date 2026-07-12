from datetime import date

import httpx

from guwenguanzhi.domain.models import Market
from guwenguanzhi.providers.security_status import OfficialSecurityStatusProvider


async def test_twse_security_status_preserves_field_semantics() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path.endswith("/announcement/notice"):
            return httpx.Response(200, json=[{"Code": "2330"}])
        if path.endswith("/announcement/punish"):
            return httpx.Response(200, json=[{"Code": "9999"}])
        if path.endswith("/exchangeReport/TWTB4U"):
            return httpx.Response(
                200,
                json=[{"Date": "1150713", "Code": "2330", "Suspension": "N"}],
            )
        raise AssertionError(path)

    provider = OfficialSecurityStatusProvider(
        timeout_seconds=1,
        user_agent="test",
        transport=httpx.MockTransport(handler),
    )
    status = await provider.security_status("2330", Market.TWSE)

    assert status.as_of == date(2026, 7, 13)
    assert status.attention is True
    assert status.disposition is False
    assert status.day_trade_eligible is True
    assert status.sell_first_suspended is False
