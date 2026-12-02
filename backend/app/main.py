from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api import analyze, export, factcheck, health, interview, jd, resume
from app.api import rewrite, sessions
from app.api import settings as settings_api
from app.core.config import Settings, get_settings
from app.core.db import Database
from app.core.errors import AppError
from app.core.llm import LLMError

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
    return app


app = create_app()
