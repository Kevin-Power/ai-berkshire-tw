import hashlib
from datetime import date, datetime
from decimal import Decimal
from statistics import median
from zoneinfo import ZoneInfo

from guwenguanzhi.domain.models import (
    AgentFinding,
    DecisionOutcome,
    Evidence,
    ResearchDecision,
    SecurityStatus,
    StockResearch,
)
from guwenguanzhi.evidence import quote_evidence, status_evidence
from guwenguanzhi.providers.base import (
    MarketDataProvider,
    SecurityStatusProvider,
    SymbolNotFoundError,
)
from guwenguanzhi.services.market_brief import DISCLAIMER


class StockResearchService:
    rule_version = "stock-observation-v1"

    def __init__(
        self,
        provider: MarketDataProvider,
        status_provider: SecurityStatusProvider | None = None,
    ) -> None:
        self._provider = provider
        self._status_provider = status_provider

    async def build(self, symbol: str, as_of: date | None = None) -> StockResearch:
        requested_at = datetime.now(ZoneInfo("Asia/Taipei"))
        quotes = await self._provider.daily_quotes(as_of)
        quote = next((item for item in quotes if item.symbol == symbol), None)
        if quote is None:
            raise SymbolNotFoundError(
                f"symbol {symbol} was not found in the latest provider dataset"
            )
        evidence = quote_evidence(quote, available_at=requested_at)
        status = (
            await self._status_provider.security_status(quote.symbol, quote.market)
            if self._status_provider is not None
            else None
        )
        evidences: tuple[Evidence, ...] = (evidence,)
        if status is not None:
            evidences += (status_evidence(status, available_at=requested_at),)
        market_volumes = [item.volume for item in quotes]
        typical_volume = Decimal(median(market_volumes)) if market_volumes else Decimal(0)
        technical = self._technical_finding(quote.change, evidence.evidence_id)
        risk = self._risk_finding(quote.volume, typical_volume, evidence.evidence_id, status)
        decision = self._judge(technical, risk, quote.volume, status)
        seed = f"stock_research|{self._provider.name}|{symbol}|{requested_at.isoformat()}"
        run_id = f"run_{hashlib.sha256(seed.encode()).hexdigest()[:20]}"
        return StockResearch(
            run_id=run_id,
            as_of=requested_at,
            provider=self._provider.name,
            symbol=quote.symbol,
            name=quote.name,
            market=quote.market,
            quote=quote,
            evidence=evidences,
            findings=(technical, risk),
            decision=decision,
            disclaimer=DISCLAIMER,
        )

    @staticmethod
    def _technical_finding(change: Decimal | None, evidence_id: str) -> AgentFinding:
        if change is None:
            return AgentFinding(
                agent="technical-agent",
                status="unknown",
                claim="缺少漲跌資料，無法判定當日價格方向。",
                supporting_evidence_ids=(evidence_id,),
                confidence=Decimal("0.2"),
            )
        direction = "上漲" if change > 0 else "下跌" if change < 0 else "持平"
        return AgentFinding(
            agent="technical-agent",
            status="observed",
            claim=f"最新交易日收盤價格方向為{direction}；單日資料不能形成趨勢結論。",
            supporting_evidence_ids=(evidence_id,),
            confidence=Decimal("0.7"),
        )

    @staticmethod
    def _risk_finding(
        volume: int,
        typical_volume: Decimal,
        evidence_id: str,
        security_status: SecurityStatus | None,
    ) -> AgentFinding:
        evidence_ids: tuple[str, ...] = (evidence_id,)
        if security_status is not None:
            status_id = status_evidence(
                security_status,
                available_at=datetime.now(ZoneInfo("Asia/Taipei")),
            ).evidence_id
            evidence_ids += (status_id,)
        if security_status is not None and security_status.disposition:
            claim = "官方資料顯示目前為處置股票，觸發研究否決條件。"
            confidence = Decimal("1")
            status = "blocked"
        elif security_status is not None and security_status.attention:
            claim = "官方資料顯示目前為注意股票，只列風險觀察。"
            confidence = Decimal("1")
            status = "caution"
        elif volume == 0:
            claim = "最新交易日成交量為零，流動性不足或資料可能不完整。"
            confidence = Decimal("0.9")
            status = "blocked"
        elif Decimal(volume) < typical_volume / Decimal(4):
            claim = "成交量低於市場中位數四分之一，需提高流動性警戒。"
            confidence = Decimal("0.7")
            status = "caution"
        else:
            claim = "未由單日成交量觸發流動性否決，但仍需注意／處置與盤中資料驗證。"
            confidence = Decimal("0.5")
            status = "open"
        return AgentFinding(
            agent="risk-agent",
            status=status,
            claim=claim,
            supporting_evidence_ids=evidence_ids,
            confidence=confidence,
        )

    def _judge(
        self,
        technical: AgentFinding,
        risk: AgentFinding,
        volume: int,
        security_status: SecurityStatus | None,
    ) -> ResearchDecision:
        evidence_ids = tuple(
            dict.fromkeys(technical.supporting_evidence_ids + risk.supporting_evidence_ids)
        )
        gaps: tuple[str, ...] = ("尚無歷史 K 線、法人籌碼、財報與新聞。",)
        if security_status is None:
            gaps += ("尚無官方注意／處置與當沖資格狀態。",)
        if volume == 0 or (security_status is not None and security_status.disposition):
            hard_block = (
                "disposition_stock"
                if security_status and security_status.disposition
                else "zero_volume"
            )
            return ResearchDecision(
                outcome=DecisionOutcome.PASS,
                time_horizon="daily_observation",
                rationale="流動性否決條件成立；不進入後續研究排名。",
                supporting_evidence_ids=evidence_ids,
                hard_blocks=(hard_block,),
                data_gaps=gaps,
                confidence=Decimal("0.8"),
                rule_version=self.rule_version,
            )
        if technical.status == "unknown":
            outcome = DecisionOutcome.GRAY_AREA
            rationale = "關鍵價格欄位缺失，暫列灰色地帶。"
            confidence = Decimal("0.2")
        elif risk.status == "caution":
            outcome = DecisionOutcome.WATCH
            rationale = "資料可用但流動性偏低，只列觀察，不形成方向判斷。"
            confidence = Decimal("0.4")
        else:
            outcome = DecisionOutcome.RESEARCH
            rationale = "通過單日資料與基本流動性檢查，可進入完整研究；尚非買進訊號。"
            confidence = Decimal("0.5")
        return ResearchDecision(
            outcome=outcome,
            time_horizon="daily_observation",
            rationale=rationale,
            supporting_evidence_ids=evidence_ids,
            data_gaps=gaps,
            confidence=confidence,
            rule_version=self.rule_version,
        )
