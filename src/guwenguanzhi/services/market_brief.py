import hashlib
from datetime import date, datetime
from zoneinfo import ZoneInfo

from guwenguanzhi.domain.models import MarketBrief, MarketLeader
from guwenguanzhi.evidence import quote_evidence
from guwenguanzhi.providers.base import MarketDataProvider

DISCLAIMER = "僅供研究與教育，不構成投資建議；資料可能延遲或不完整。"


class MarketBriefService:
    def __init__(self, provider: MarketDataProvider) -> None:
        self._provider = provider

    async def build(self, as_of: date | None = None) -> MarketBrief:
        requested_at = datetime.now(ZoneInfo("Asia/Taipei"))
        quotes = await self._provider.daily_quotes(as_of)
        market_date = max(quote.trading_date for quote in quotes)
        evidence = tuple(
            quote_evidence(quote, available_at=requested_at)
            for quote in sorted(quotes, key=lambda item: (item.market, item.symbol))
        )
        evidence_by_subject = {item.subject: item.evidence_id for item in evidence}
        leaders = tuple(
            MarketLeader(
                symbol=quote.symbol,
                name=quote.name,
                close=quote.close,
                change=quote.change,
                volume=quote.volume,
                evidence_id=evidence_by_subject[f"{quote.market}:{quote.symbol}"],
            )
            for quote in sorted(
                quotes,
                key=lambda item: (item.change is not None, item.change or 0, item.volume),
                reverse=True,
            )[:10]
        )
        run_seed = f"market_brief|{self._provider.name}|{market_date}|{requested_at.isoformat()}"
        run_id = f"run_{hashlib.sha256(run_seed.encode()).hexdigest()[:20]}"
        return MarketBrief(
            run_id=run_id,
            as_of=requested_at,
            provider=self._provider.name,
            market_date=market_date,
            securities=len(quotes),
            advancers=sum(1 for quote in quotes if quote.change is not None and quote.change > 0),
            decliners=sum(1 for quote in quotes if quote.change is not None and quote.change < 0),
            unchanged=sum(1 for quote in quotes if quote.change == 0),
            total_volume=sum(quote.volume for quote in quotes),
            leaders=leaders,
            evidence=evidence,
            disclaimer=DISCLAIMER,
        )
