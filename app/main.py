from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from app.api import auth, materials, programs, stats
from app.api.dependencies import Db
from app.config import Settings
from app.database import make_session_factory
from app.schemas import HealthResponse


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    factory = make_session_factory(settings.database_url)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        factory.kw["bind"].dispose()

    app = FastAPI(title="Education Platform Admin API", version="1.0.0", lifespan=lifespan)
    app.state.settings = settings
    app.state.session_factory = factory
    for router in (auth.router, programs.router, materials.router, stats.router):
        app.include_router(router, prefix="/api/v1")

    @app.get("/health", tags=["Service"], response_model=HealthResponse)
    def health(session: Db):
        session.execute(text("SELECT 1"))
        return {"status": "ok"}

    return app
