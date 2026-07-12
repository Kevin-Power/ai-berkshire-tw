import hashlib
import json
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from guwenguanzhi.domain.models import Evidence, MarketQuote, SecurityStatus


def _json_default(value: object) -> str:
    if isinstance(value, (date, datetime, Decimal)):
        return str(value)
    raise TypeError(f"Unsupported canonical JSON value: {type(value).__name__}")


def canonical_json(payload: Any) -> str:
    return json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=_json_default,
    )


def quote_evidence(quote: MarketQuote, *, available_at: datetime) -> Evidence:
    payload = quote.model_dump(mode="json")
    encoded = canonical_json(payload).encode("utf-8")
    payload_hash = hashlib.sha256(encoded).hexdigest()
    identity = canonical_json(
        {
            "provider": quote.provider,
            "subject": f"{quote.market}:{quote.symbol}",
            "observed_at": quote.observed_at,
            "payload_hash": payload_hash,
        }
    ).encode("utf-8")
    evidence_id = f"ev_{hashlib.sha256(identity).hexdigest()[:24]}"
    return Evidence(
        evidence_id=evidence_id,
        kind="market_quote",
        subject=f"{quote.market}:{quote.symbol}",
        observed_at=quote.observed_at,
        available_at=available_at,
        provider=quote.provider,
        source_url=quote.source_url,
        payload_hash=payload_hash,
    )


def status_evidence(status: SecurityStatus, *, available_at: datetime) -> Evidence:
    payload = status.model_dump(mode="json")
    payload_hash = hashlib.sha256(canonical_json(payload).encode()).hexdigest()
    subject = f"{status.market}:{status.symbol}"
    identity = canonical_json(
        {
            "provider": status.provider,
            "subject": subject,
            "as_of": status.as_of,
            "payload_hash": payload_hash,
        }
    ).encode()
    return Evidence(
        evidence_id=f"ev_{hashlib.sha256(identity).hexdigest()[:24]}",
        kind="security_status",
        subject=subject,
        observed_at=datetime.combine(
            status.as_of,
            datetime.min.time(),
            tzinfo=available_at.tzinfo,
        ),
        available_at=available_at,
        provider=status.provider,
        source_url=" | ".join(status.source_urls),
        payload_hash=payload_hash,
    )
