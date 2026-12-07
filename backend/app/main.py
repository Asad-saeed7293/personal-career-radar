import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import admin, auth, briefings, dashboard, discoveries, export, health, missions, projects, resources, settings as settings_routes, skills
from app.config import get_settings
from app.services.scheduler_service import SchedulerService
from app.utils.errors import ApiError

logger = logging.getLogger("app")


@asynccontextmanager
async def _lifespan(app: FastAPI):
    scheduler_service = SchedulerService()
    scheduler_service.start()
    app.state.scheduler_service = scheduler_service
    try:
        yield
    finally:
        scheduler_service.shutdown()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="AI Learning Engine API", lifespan=_lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(ApiError)
    async def api_error_handler(request: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error on %s", request.url.path)
        return JSONResponse(
            status_code=500,
            content={"error": {"code": "internal_error", "message": "An internal error occurred."}},
        )

    app.include_router(health.router, prefix="/api")
    app.include_router(auth.router, prefix="/api")
    app.include_router(admin.router, prefix="/api")
    app.include_router(discoveries.router, prefix="/api")
    app.include_router(dashboard.router, prefix="/api")
    app.include_router(skills.router, prefix="/api")
    app.include_router(missions.router, prefix="/api")
    app.include_router(briefings.router, prefix="/api")
    app.include_router(settings_routes.router, prefix="/api")
    app.include_router(export.router, prefix="/api")
    app.include_router(projects.router, prefix="/api")
    app.include_router(resources.router, prefix="/api")

    return app


app = create_app()
