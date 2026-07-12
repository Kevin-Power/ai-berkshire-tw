from datetime import date
from typing import Any, ClassVar

import httpx

from guwenguanzhi.domain.models import Market, SecurityStatus
from guwenguanzhi.providers.base import ProviderError
from guwenguanzhi.providers.twse import TwseMarketDataProvider


class DemoSecurityStatusProvider:
    name = "demo-risk"

    async def security_status(self, symbol: str, market: Market) -> SecurityStatus:
        return SecurityStatus(
            market=market,
            symbol=symbol,
            as_of=date(2026, 7, 8),
            attention=False,
            disposition=False,
            day_trade_eligible=True,
            sell_first_suspended=False,
            provider=self.name,
            source_urls=("demo://security-status/2026-07-08",),
        )


class OfficialSecurityStatusProvider:
    name = "official-risk"
    TWSE_URLS: ClassVar[dict[str, str]] = {
        "attention": "https://openapi.twse.com.tw/v1/announcement/notice",
        "disposition": "https://openapi.twse.com.tw/v1/announcement/punish",
        "day_trade": "https://openapi.twse.com.tw/v1/exchangeReport/TWTB4U",
    }
    TPEX_URLS: ClassVar[dict[str, str]] = {
        "attention": "https://www.tpex.org.tw/openapi/v1/tpex_trading_warning_information",
        "disposition": "https://www.tpex.org.tw/openapi/v1/tpex_disposal_information",
        "day_trade": "https://www.tpex.org.tw/openapi/v1/tpex_securities",
    }

    def __init__(
        self,
        *,
        timeout_seconds: float,
        user_agent: str,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._timeout = timeout_seconds
        self._headers = {"User-Agent": user_agent, "Accept": "application/json"}
        self._transport = transport

    async def security_status(self, symbol: str, market: Market) -> SecurityStatus:
        urls = self.TWSE_URLS if market == Market.TWSE else self.TPEX_URLS
        payloads: dict[str, list[dict[str, Any]]] = {}
        try:
            async with httpx.AsyncClient(
                timeout=self._timeout,
                headers=self._headers,
                transport=self._transport,
            ) as client:
                for kind, url in urls.items():
                    response = await client.get(url)
                    response.raise_for_status()
                    payload = response.json()
                    if not isinstance(payload, list):
                        raise ProviderError(f"{market} {kind} schema drift: expected a list")
                    payloads[kind] = [row for row in payload if isinstance(row, dict)]
        except (httpx.HTTPError, ValueError) as exc:
            raise ProviderError(f"{market} risk request failed: {type(exc).__name__}") from exc
        code_field = "Code" if market == Market.TWSE else "SecuritiesCompanyCode"
        day_code_field = "Code" if market == Market.TWSE else "證券代號"
        attention = any(
            str(row.get(code_field, "")).strip() == symbol
            for row in payloads["attention"]
        )
        disposition = any(
            str(row.get(code_field, "")).strip() == symbol for row in payloads["disposition"]
        )
        day_row = next(
            (
                row
                for row in payloads["day_trade"]
                if str(row.get(day_code_field, "")).strip() == symbol
            ),
            None,
        )
        date_field = "Date" if market == Market.TWSE else "資料日期"
        dates = [
            parsed
            for row in payloads["day_trade"]
            if (parsed := TwseMarketDataProvider._parse_roc_date(row.get(date_field))) is not None
        ]
        if not dates:
            raise ProviderError(f"{market} risk schema drift: no valid date")
        suspension_field = (
            "Suspension" if market == Market.TWSE else "暫停現股賣出後現款買進當沖註記"
        )
        return SecurityStatus(
            market=market,
            symbol=symbol,
            as_of=max(dates),
            attention=attention,
            disposition=disposition,
            day_trade_eligible=day_row is not None,
            sell_first_suspended=(
                day_row is not None and str(day_row.get(suspension_field, "")).upper() == "Y"
            ),
            provider=self.name,
            source_urls=tuple(urls.values()),
        )
