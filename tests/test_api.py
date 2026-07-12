from fastapi.testclient import TestClient

from guwenguanzhi.api.app import create_app
from guwenguanzhi.config import Settings


def test_health_ready_and_market_brief() -> None:
    settings = Settings(
        _env_file=None,
        environment="test",
        data_provider="demo",
        database_url="sqlite:///:memory:",
    )
    with TestClient(create_app(settings)) as client:
        assert client.get("/health").json()["status"] == "ok"
        assert client.get("/ready").json()["status"] == "ready"

        response = client.post("/api/v1/market/brief?as_of=2026-07-08")
        assert response.status_code == 200
        assert response.json()["provider"] == "demo"

        latest = client.get("/api/v1/market/brief/latest")
        assert latest.status_code == 200
        assert latest.json()["run_id"] == response.json()["run_id"]

        research = client.post("/api/v1/research/2330?as_of=2026-07-08")
        assert research.status_code == 200
        assert research.json()["decision"]["outcome"] == "research"

        latest_research = client.get("/api/v1/research/2330/latest")
        assert latest_research.status_code == 200
        assert latest_research.json()["run_id"] == research.json()["run_id"]

        risk = client.get("/api/v1/risk/TWSE/2330")
        assert risk.status_code == 200
        assert risk.json()["day_trade_eligible"] is True


def test_latest_returns_404_before_generation() -> None:
    settings = Settings(_env_file=None, environment="test", database_url="sqlite:///:memory:")
    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/market/brief/latest")
    assert response.status_code == 404


def test_thesis_mutations_require_admin_key() -> None:
    settings = Settings(
        _env_file=None,
        environment="test",
        database_url="sqlite:///:memory:",
        admin_api_key="test-secret",
    )
    payload = {
        "symbol": "2330",
        "title": "先進製程長期競爭力",
        "thesis_text": "先進製程與客戶信任能支持長期競爭優勢。",
    }
    with TestClient(create_app(settings)) as client:
        assert client.post("/api/v1/theses", json=payload).status_code == 401
        created_response = client.post(
            "/api/v1/theses",
            json=payload,
            headers={"X-Admin-Key": "test-secret"},
        )
        assert created_response.status_code == 201
        created = created_response.json()

        event_response = client.post(
            f"/api/v1/theses/{created['thesis_id']}/events",
            json={
                "event_type": "assumption_change",
                "summary": "主要客戶調整資本支出假設。",
                "source_url": "https://example.com/filing",
                "observed_at": "2026-07-13T09:00:00+08:00",
                "material": True,
            },
            headers={"X-Admin-Key": "test-secret"},
        )
        assert event_response.status_code == 200
        assert event_response.json()["status"] == "changed"
        assert event_response.json()["events"][0]["evidence_id"].startswith("ev_")

        listed = client.get("/api/v1/theses").json()
        assert len(listed) == 1
        assert listed[0]["events"] == []


def test_trade_review_api_uses_explicit_costs() -> None:
    settings = Settings(_env_file=None, environment="test", database_url="sqlite:///:memory:")
    with TestClient(create_app(settings)) as client:
        response = client.post(
            "/api/v1/reviews/trade",
            json={
                "symbol": "2330",
                "entry_at": "2026-07-13T09:05:00+08:00",
                "exit_at": "2026-07-13T13:20:00+08:00",
                "entry_price": "100",
                "exit_price": "101",
                "quantity": 1000,
                "costs": {
                    "commission_rate": "0.001425",
                    "tax_rate": "0.003",
                    "slippage_bps": "5",
                    "version": "test",
                },
            },
        )
    assert response.status_code == 200
    assert response.json()["net_pnl"] == "310.08"
