"""
SessionGen - Telegram Session Converter Backend
FastAPI server that handles Telegram authentication and session generation.

Run with: uvicorn main:app --host 0.0.0.0 --port 8000
"""

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import ALLOWED_ORIGINS, API_SECRET_KEY
from routes.telegram import router as telegram_router
from services.telethon_service import cleanup_expired_sessions


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle - start background tasks."""
    # Start session cleanup task
    cleanup_task = asyncio.create_task(cleanup_expired_sessions())
    yield
    # Cancel cleanup task on shutdown
    cleanup_task.cancel()
    try:
        await cleanup_task
    except asyncio.CancelledError:
        pass


app = FastAPI(
    title="SessionGen API",
    description="Telegram session string generation service",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)


@app.middleware("http")
async def verify_api_key(request: Request, call_next):
    """Verify the API secret key on all /api/ routes."""
    if request.url.path.startswith("/api/"):
        api_key = request.headers.get("X-API-Key", "")
        if API_SECRET_KEY and api_key != API_SECRET_KEY:
            return JSONResponse(
                status_code=403,
                content={"detail": "Invalid API key"},
            )
    response = await call_next(request)
    return response


# Rate limiting: simple in-memory rate limiter
request_counts: dict[str, list[float]] = {}
RATE_LIMIT = 10  # requests
RATE_WINDOW = 60  # seconds


@app.middleware("http")
async def rate_limit(request: Request, call_next):
    """Basic rate limiting per IP address."""
    import time

    if request.url.path.startswith("/api/"):
        client_ip = request.client.host if request.client else "unknown"
        now = time.time()

        if client_ip not in request_counts:
            request_counts[client_ip] = []

        # Clean old entries
        request_counts[client_ip] = [
            t for t in request_counts[client_ip] if now - t < RATE_WINDOW
        ]

        if len(request_counts[client_ip]) >= RATE_LIMIT:
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please slow down."},
            )

        request_counts[client_ip].append(now)

    response = await call_next(request)
    return response


# Include routes
app.include_router(telegram_router)


@app.get("/")
async def root():
    return {
        "service": "SessionGen API",
        "status": "running",
        "version": "1.0.0",
    }


@app.get("/health")
async def health():
    return {"status": "ok"}
