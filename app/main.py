"""
NeighbourPlate API entrypoint.

Run locally with:  uvicorn app.main:app --reload
For a clean console (recommended), disable uvicorn's own access log and
rely on this app's request-logging middleware instead — it's one line per
request including timing, versus uvicorn's line with no timing:
  uvicorn app.main:app --reload --no-access-log
"""

import logging
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.core.exceptions import NeighbourPlateError
from app.core.logging import configure_logging
from app.routers import auth, meals, orders, ratings, users

configure_logging()
logger = logging.getLogger("neighbourplate")

app = FastAPI(
    title=settings.app_name,
    description="Hyperlocal home-cooked meal sharing for housing societies.",
    version="0.1.0",
    debug=settings.debug and not settings.is_production,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Request logging ---
# One short line per request: method, path, status, duration. No bodies,
# no SQL, no headers — just enough to see what happened and how long it took.
# OPTIONS preflight requests are skipped since they're CORS plumbing, not
# application traffic, and would otherwise double the noise.
@app.middleware("http")
async def log_requests(request: Request, call_next):
    if request.method == "OPTIONS":
        return await call_next(request)

    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000

    log_line = f"{request.method} {request.url.path} -> {response.status_code} ({duration_ms:.0f}ms)"
    if response.status_code >= 500:
        logger.error(log_line)
    elif response.status_code >= 400:
        logger.warning(log_line)
    else:
        logger.info(log_line)

    return response


# --- Global exception handling ---
# Any NeighbourPlateError (or subclass) raised anywhere in the app is caught
# here and turned into a consistent JSON response, so individual routers
# never need repetitive try/except blocks for expected business errors.
@app.exception_handler(NeighbourPlateError)
async def neighbourplate_exception_handler(request: Request, exc: NeighbourPlateError):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    # Catch-all safety net: never leak stack traces or internals to clients.
    # This is the one place a full traceback is worth logging — it's a bug,
    # not expected request-level noise.
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "An unexpected error occurred."})


# --- Routers ---
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(meals.router)
app.include_router(orders.router)
app.include_router(ratings.router)


@app.get("/health", tags=["meta"])
def health_check():
    """Simple liveness endpoint for uptime monitors / hosting platform health checks."""
    return {"status": "ok", "environment": settings.environment}
