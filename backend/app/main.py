from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import Response
from starlette.staticfiles import StaticFiles

from app.api import analyze, export, factcheck, health, interview, jd, resume
from app.api import rewrite, sessions
from app.api import settings as settings_api
from app.core.config import Settings, get_settings
from app.core.db import Database
from app.core.errors import AppError
from app.core.llm import LLMError


class SPAStaticFiles(StaticFiles):
    """Static files with an index.html fallback for client-side routes.

    ``html=True`` alone serves index.html for ``/`` but answers 404 on a direct
    reload of a vue-router history URL such as ``/sessions/<id>``. Fall back to
    index.html for extension-less paths; missing assets keep returning 404.
    """

    async def get_response(self, path: str, scope) -> Response:
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code == 404 and self._is_spa_route(path):
                return await super().get_response("index.html", scope)
            raise

    @staticmethod
    def _is_spa_route(path: str) -> bool:
        # Starlette hands us OS-separated paths on Windows ("api\\x"), so
        # normalize separators before deciding whether this is an API path.
        normalized = path.replace("\\", "/").lstrip("/")
        if normalized == "api" or normalized.startswith("api/"):
            # Unknown API paths must stay 404 JSON, not the app shell.
            return False
        return not Path(normalized).suffix


def resolve_frontend_dist(settings: Settings) -> Path | None:
    candidates = [
        settings.frontend_dist,
        Path(__file__).resolve().parents[2] / "frontend" / "dist",  # repo checkout
        Path(__file__).resolve().parents[1] / "frontend" / "dist",  # container
    ]
    for candidate in candidates:
        if candidate is not None and candidate.is_dir():
            return candidate
    return None


LLM_ERROR_STATUS = {
    "missing_api_key": 400,
    "invalid_json": 502,
    "llm_request_failed": 502,
}


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    app = FastAPI(title="opresume")
    db = Database(settings.db_url)
    db.create_all()
    app.state.settings = settings
    app.state.db = db

    @app.exception_handler(AppError)
    async def _handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        error: dict = {"code": exc.code, "message": exc.message}
        if exc.issues is not None:
            error["issues"] = exc.issues
        return JSONResponse(status_code=exc.status, content={"error": error})

    @app.exception_handler(LLMError)
    async def _handle_llm_error(request: Request, exc: LLMError) -> JSONResponse:
        # Every pipeline stage and the settings test endpoint surface LLM
        # failures through the same envelope instead of a bare 500.
        status = LLM_ERROR_STATUS.get(exc.code, 500)
        return JSONResponse(
            status_code=status,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    app.include_router(health.router)
    app.include_router(sessions.router)
    app.include_router(resume.router)
    app.include_router(jd.router)
    app.include_router(analyze.router)
    app.include_router(rewrite.router)
    app.include_router(factcheck.router)
    app.include_router(interview.router)
    app.include_router(export.router)
    app.include_router(settings_api.router)

    frontend_dist = resolve_frontend_dist(settings)
    if frontend_dist is not None:
        # Mounted last so every /api router above takes precedence.
        app.mount("/", SPAStaticFiles(directory=frontend_dist, html=True), name="frontend")
    return app


app = create_app()
