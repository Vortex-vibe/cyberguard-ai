"""CyberGuard AI FastAPI application.

Run: uvicorn app.main:app --reload --port 8000   (from backend/)
API base: /api/v1   WebSocket: /ws/events?token=<access_token>
"""
from __future__ import annotations

import asyncio
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager

import jwt
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api import analysis, assistant, auth, live, platform
from app.core.config import settings
from app.core.security import decode_token
from app.database.session import SessionLocal, init_db
from app.models.models import User
from app.websocket.manager import manager


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()  # create_all (SQLite dev) + seed roles; Alembic owns prod schema
    yield


app = FastAPI(title="CyberGuard AI API", version=settings.version, lifespan=lifespan,
              description="Botnet traffic detection: Random Forest + Isolation Forest + "
                          "rule engine + transparent risk scoring + RAG assistant. "
                          "Live traffic shows real HTTP requests to this server analysed in "
                          "real time. Model training data is simulated and labelled as such.")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Bypass-Tunnel-Reminder"],
)


class RateLimitMiddleware:
    """In-process per-IP sliding-window rate limit (env-configurable)."""

    def __init__(self, app):
        self.app = app
        self.hits: dict[str, deque] = defaultdict(deque)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        ip = (scope.get("client") or ("unknown",))[0]
        now = time.time()
        window = self.hits[ip]
        while window and window[0] < now - 60:
            window.popleft()
        if len(window) >= settings.rate_limit_per_minute:
            response = JSONResponse({"detail": "Rate limit exceeded, try again shortly"},
                                    status_code=429)
            await response(scope, receive, send)
            return
        window.append(now)
        await self.app(scope, receive, send)


app.add_middleware(RateLimitMiddleware)


class LiveTrafficMiddleware:
    """Record + analyse every real HTTP request hitting this server.

    Runs after the response is sent, in a worker thread, so it never
    delays or breaks the actual response. Client IPs are stored only
    hashed/truncated.
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        manager.set_loop(asyncio.get_running_loop())
        headers = {k.decode("latin-1").lower(): v.decode("latin-1")
                   for k, v in scope.get("headers", [])}
        forwarded = headers.get("x-forwarded-for", "").split(",")[0].strip()
        client_ip = forwarded or (scope.get("client") or ("unknown",))[0]
        try:
            request_bytes = int(headers.get("content-length") or 0)
        except ValueError:
            request_bytes = 0
        status = {"code": 500}
        sent = {"bytes": 0}
        started = time.perf_counter()

        async def send_wrapper(message):
            if message["type"] == "http.response.start":
                status["code"] = message["status"]
            elif message["type"] == "http.response.body":
                sent["bytes"] += len(message.get("body") or b"")
            await send(message)

        try:
            await self.app(scope, receive, send_wrapper)
        finally:
            duration_ms = (time.perf_counter() - started) * 1000
            path = scope.get("path", "/")
            if scope.get("query_string"):
                path = f"{path}?{scope['query_string'].decode('latin-1')[:200]}"
            asyncio.get_running_loop().run_in_executor(
                None, _record_live, scope.get("method", "GET"), path,
                status["code"], duration_ms, sent["bytes"], request_bytes,
                client_ip, headers.get("user-agent", ""))


def _record_live(method, path, status_code, duration_ms, response_bytes,
                 request_bytes, client_ip, user_agent):
    from app.services.live import record_request

    db = SessionLocal()
    try:
        record_request(db, method=method, path=path, status_code=status_code,
                       duration_ms=duration_ms, response_bytes=response_bytes,
                       request_bytes=request_bytes, client_ip=client_ip,
                       user_agent=user_agent)
    except Exception:
        db.rollback()  # live recording must never break the server
    finally:
        db.close()


app.add_middleware(LiveTrafficMiddleware)


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(_request: Request, exc: StarletteHTTPException):
    return JSONResponse({"detail": str(exc.detail)}, status_code=exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation_handler(_request: Request, exc: RequestValidationError):
    messages = "; ".join(
        f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in exc.errors())
    return JSONResponse({"detail": messages or "Validation error"}, status_code=422)


@app.exception_handler(Exception)
async def unhandled_handler(_request: Request, _exc: Exception):
    return JSONResponse({"detail": "Internal server error"}, status_code=500)


@app.get("/")
def root():
    return {"name": "CyberGuard AI API", "version": settings.version,
            "docs": "/docs", "api_base": "/api/v1",
            "note": "Live traffic = real requests to this server. Model training data is simulated and labelled."}


@app.get("/health")
def root_health():
    return {"status": "ok", "version": settings.version}


for router in (auth.router, analysis.router, assistant.router, platform.router, live.router):
    app.include_router(router, prefix="/api/v1")


@app.websocket("/ws/events")
@app.websocket("/api/v1/ws/events")
async def ws_events(websocket: WebSocket, token: str = ""):
    """Real-event stream: live analysed server traffic + analysis progress."""
    try:
        claims = decode_token(token, expected_type="access")
    except jwt.PyJWTError:
        await websocket.close(code=4401)
        return
    db = SessionLocal()
    try:
        user = db.get(User, int(claims.get("sub", 0)))
        # Capture plain values before closing: accessing lazy relationships
        # (user.role) on a detached instance raises DetachedInstanceError.
        user_email = user.email if user else None
        user_role = user.role_name if user else None
        user_active = bool(user and user.is_active)
    finally:
        db.close()
    if not user_email or not user_active:
        await websocket.close(code=4401)
        return
    await manager.connect(websocket)
    try:
        await websocket.send_json(manager.make_event(
            "hello", f"Connected to CyberGuard AI event stream as {user_email}",
            {"user": user_email, "role": user_role}))
        while True:
            try:
                await asyncio.wait_for(websocket.receive_text(), timeout=15)
            except asyncio.TimeoutError:
                await websocket.send_json(manager.make_event(
                    "health", "System heartbeat",
                    {"status": "ok", "connections": len(manager.connections)}))
    except WebSocketDisconnect:
        pass
    finally:
        manager.disconnect(websocket)
