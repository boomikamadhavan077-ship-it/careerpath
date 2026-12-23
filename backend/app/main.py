import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.routes import (
    aptitude,
    auth,
    communication,
    dsa,
    group_discussion,
    health,
    interview,
    linkedin,
    profile,
    programming,
    progress,
    resume,
)
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.core.rate_limit import limiter

settings = get_settings()
setup_logging(settings.debug)
logger = logging.getLogger("careerpath")


def create_app() -> FastAPI:
    app_settings = get_settings()
    is_prod = app_settings.environment.lower() == "production"
    app = FastAPI(
        title=app_settings.app_name,
        version=app_settings.app_version,
        docs_url=None if is_prod else "/docs",
        redoc_url=None if is_prod else "/redoc",
    )

    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    @app.middleware("http")
    async def limit_json_body_size(request: Request, call_next):
        content_type = (request.headers.get("content-type") or "").lower()
        content_length = request.headers.get("content-length")
        if content_length and "multipart/form-data" not in content_type:
            try:
                if int(content_length) > 2 * 1024 * 1024:
                    return JSONResponse(
                        status_code=413,
                        content={"detail": "Request payload exceeds the 2 MB limit."},
                    )
            except ValueError:
                return JSONResponse(status_code=400, content={"detail": "Invalid Content-Length header."})
        return await call_next(request)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected internal error occurred."},
        )

    api_prefix = "/api/v1"
    app.include_router(health.router, prefix=api_prefix)
    app.include_router(auth.router, prefix=api_prefix)
    app.include_router(profile.router, prefix=api_prefix)
    app.include_router(resume.router, prefix=api_prefix)
    app.include_router(linkedin.router, prefix=api_prefix)
    app.include_router(interview.router, prefix=api_prefix)
    app.include_router(communication.router, prefix=api_prefix)
    app.include_router(group_discussion.router, prefix=api_prefix)
    app.include_router(aptitude.router, prefix=api_prefix)
    app.include_router(programming.router, prefix=api_prefix)
    app.include_router(dsa.router, prefix=api_prefix)
    app.include_router(progress.router, prefix=api_prefix)

    return app


app = create_app()
