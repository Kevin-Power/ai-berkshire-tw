import hmac
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import date
from pathlib import Path
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from guwenguanzhi import __version__
from guwenguanzhi.config import Settings, get_settings
from guwenguanzhi.domain.models import (
    Market,
    MarketBrief,
    SecurityStatus,
    StockResearch,
    Thesis,
    ThesisCreate,
    ThesisEventCreate,
    TradeReview,
    TradeReviewRequest,
)
from guwenguanzhi.providers import ProviderError, SymbolNotFoundError
from guwenguanzhi.providers.base import MarketDataProvider, SecurityStatusProvider
from guwenguanzhi.providers.factory import build_provider, build_status_provider
from guwenguanzhi.services import MarketBriefService, StockResearchService, review_trade
from guwenguanzhi.storage import Database, RunRepository, ThesisRepository

PACKAGE_ROOT = Path(__file__).resolve().parent.parent
templates = Jinja2Templates(directory=PACKAGE_ROOT / "templates")

def create_app(settings: Settings | None = None) -> FastAPI:
    runtime_settings = settings or get_settings()
    database = Database(runtime_settings.database_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        database.create_schema()
        app.state.database = database
        app.state.repository = RunRepository(database)
        app.state.thesis_repository = ThesisRepository(database)
        app.state.provider = build_provider(runtime_settings)
        app.state.status_provider = build_status_provider(runtime_settings)
        yield
        database.engine.dispose()

    app = FastAPI(
        title="股文觀指 AI 投資研究系統",
        version=__version__,
        description="Evidence-first Taiwan equity research. Research only; no trading.",
        lifespan=lifespan,
    )
    app.mount("/static", StaticFiles(directory=PACKAGE_ROOT / "static"), name="static")

    def repository(request: Request) -> RunRepository:
        return request.app.state.repository  # type: ignore[no-any-return]

    def provider(request: Request) -> MarketDataProvider:
        return request.app.state.provider  # type: ignore[no-any-return]

    def thesis_repository(request: Request) -> ThesisRepository:
        return request.app.state.thesis_repository  # type: ignore[no-any-return]

    def status_provider(request: Request) -> SecurityStatusProvider:
        return request.app.state.status_provider  # type: ignore[no-any-return]

    def require_admin(x_admin_key: Annotated[str | None, Header()] = None) -> None:
        configured = runtime_settings.admin_api_key
        if configured is None:
            raise HTTPException(status_code=503, detail="admin mutations are not configured")
        if x_admin_key is None or not hmac.compare_digest(
            x_admin_key,
            configured.get_secret_value(),
        ):
            raise HTTPException(status_code=401, detail="invalid admin key")

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    async def dashboard(request: Request) -> HTMLResponse:
        return templates.TemplateResponse(
            request=request,
            name="dashboard.html",
            context={"provider": runtime_settings.data_provider, "version": __version__},
        )

    @app.get("/health", tags=["operations"])
    async def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    @app.get("/ready", tags=["operations"])
    async def ready(request: Request) -> dict[str, str]:
        db: Database = request.app.state.database
        if not db.ready():
            raise HTTPException(status_code=503, detail="database is not ready")
        return {"status": "ready", "database": "connected"}

    @app.post("/api/v1/market/brief", response_model=MarketBrief, tags=["market"])
    async def create_market_brief(
        data_provider: Annotated[MarketDataProvider, Depends(provider)],
        run_repository: Annotated[RunRepository, Depends(repository)],
        as_of: Annotated[date | None, Query()] = None,
    ) -> MarketBrief:
        try:
            brief = await MarketBriefService(data_provider).build(as_of)
        except ProviderError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        run_repository.save_market_brief(brief)
        return brief

    @app.get("/api/v1/market/brief/latest", response_model=MarketBrief, tags=["market"])
    async def latest_market_brief(
        run_repository: Annotated[RunRepository, Depends(repository)],
    ) -> MarketBrief:
        brief = run_repository.latest_market_brief()
        if brief is None:
            raise HTTPException(status_code=404, detail="no market brief has been generated")
        return brief

    @app.post("/api/v1/research/{symbol}", response_model=StockResearch, tags=["research"])
    async def create_stock_research(
        symbol: str,
        data_provider: Annotated[MarketDataProvider, Depends(provider)],
        risk_provider: Annotated[SecurityStatusProvider, Depends(status_provider)],
        run_repository: Annotated[RunRepository, Depends(repository)],
        as_of: Annotated[date | None, Query()] = None,
    ) -> StockResearch:
        normalized = symbol.strip().upper()
        try:
            research = await StockResearchService(data_provider, risk_provider).build(
                normalized,
                as_of,
            )
        except SymbolNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ProviderError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        run_repository.save_stock_research(research)
        return research

    @app.get(
        "/api/v1/risk/{market}/{symbol}",
        response_model=SecurityStatus,
        tags=["risk"],
    )
    async def get_security_status(
        market: Market,
        symbol: str,
        risk_provider: Annotated[SecurityStatusProvider, Depends(status_provider)],
    ) -> SecurityStatus:
        try:
            return await risk_provider.security_status(symbol.strip().upper(), market)
        except ProviderError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    @app.get(
        "/api/v1/research/{symbol}/latest",
        response_model=StockResearch,
        tags=["research"],
    )
    async def latest_stock_research(
        symbol: str,
        run_repository: Annotated[RunRepository, Depends(repository)],
    ) -> StockResearch:
        research = run_repository.latest_stock_research(symbol.strip().upper())
        if research is None:
            raise HTTPException(status_code=404, detail="no stock research has been generated")
        return research

    @app.get("/api/v1/theses", response_model=list[Thesis], tags=["thesis"])
    async def list_theses(
        thesis_store: Annotated[ThesisRepository, Depends(thesis_repository)],
    ) -> list[Thesis]:
        return list(thesis_store.list())

    @app.post(
        "/api/v1/theses",
        response_model=Thesis,
        status_code=201,
        tags=["thesis"],
        dependencies=[Depends(require_admin)],
    )
    async def create_thesis(
        payload: ThesisCreate,
        thesis_store: Annotated[ThesisRepository, Depends(thesis_repository)],
    ) -> Thesis:
        return thesis_store.create(payload)

    @app.get("/api/v1/theses/{thesis_id}", response_model=Thesis, tags=["thesis"])
    async def get_thesis(
        thesis_id: str,
        thesis_store: Annotated[ThesisRepository, Depends(thesis_repository)],
    ) -> Thesis:
        thesis = thesis_store.get(thesis_id)
        if thesis is None:
            raise HTTPException(status_code=404, detail="thesis was not found")
        return thesis

    @app.post(
        "/api/v1/theses/{thesis_id}/events",
        response_model=Thesis,
        tags=["thesis"],
        dependencies=[Depends(require_admin)],
    )
    async def add_thesis_event(
        thesis_id: str,
        payload: ThesisEventCreate,
        thesis_store: Annotated[ThesisRepository, Depends(thesis_repository)],
    ) -> Thesis:
        thesis = thesis_store.add_event(thesis_id, payload)
        if thesis is None:
            raise HTTPException(status_code=404, detail="thesis was not found")
        return thesis

    @app.post("/api/v1/reviews/trade", response_model=TradeReview, tags=["review"])
    async def create_trade_review(payload: TradeReviewRequest) -> TradeReview:
        try:
            return review_trade(payload)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    return app


app = create_app()
