from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .ai.base import AIProviderError, AIUnavailableError
from .api import auth, exercises, insights, sessions, vocabulary
from .config import get_settings
from .db import SessionLocal

log = logging.getLogger("parole_coach")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    from .services.privacy import purge_expired

    try:
        with SessionLocal() as db:
            purge_expired(db)
    except Exception:  # noqa: BLE001 - base pas encore migrée, etc.
        log.warning("Purge de conservation non exécutée au démarrage.", exc_info=True)
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Parole — coach de communication orale",
        version="0.1.0",
        lifespan=lifespan,
        docs_url=None if settings.is_production else "/api/docs",
        openapi_url=None if settings.is_production else "/api/openapi.json",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.exception_handler(AIUnavailableError)
    async def _ai_unavailable(_req: Request, exc: AIUnavailableError):
        return JSONResponse(status_code=503, content={"detail": {"code": "ai_unavailable", "message": str(exc)}})

    @app.exception_handler(AIProviderError)
    async def _ai_error(_req: Request, exc: AIProviderError):
        return JSONResponse(status_code=502, content={"detail": {"code": "ai_error", "message": str(exc)}})

    for router in (auth.router, sessions.router, vocabulary.router, exercises.router, insights.router):
        app.include_router(router)

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok"}

    return app


app = create_app()
