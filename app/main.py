"""
NeighbourPlate API entrypoint.

Run locally with:  uvicorn app.main:app --reload
"""

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.core.exceptions import NeighbourPlateError
from app.routers import auth, meals, orders, ratings, users

logging.basicConfig(
    level=logging.INFO if settings.is_production else logging.DEBUG,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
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


# --- Global exception handling ---
# Any NeighbourPlateError (or subclass) raised anywhere in the app is caught
# here and turned into a consistent JSON response, so individual routers
# never need repetitive try/except blocks for expected business errors.
@app.exception_handler(NeighbourPlateError)
async def neighbourplate_exception_handler(request: Request, exc: NeighbourPlateError):
    logger.warning("Handled error on %s %s: %s", request.method, request.url.path, exc.message)
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    # Catch-all safety net: never leak stack traces or internals to clients.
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


@app.get("/")
async def root():
    return {
        "message": "NeighbourPlate API is running!"
    }
