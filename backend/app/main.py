from fastapi import FastAPI
from app.core.config import Settings, get_settings
from app.core.db import Database
from app.api import health, sessions
from app.api import settings as settings_api


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    app = FastAPI(title="opresume")
    db = Database(settings.db_url)
    db.create_all()
    app.state.settings = settings
    app.state.db = db
    app.include_router(health.router)
    app.include_router(sessions.router)
    app.include_router(settings_api.router)
    return app


app = create_app()
