"""In-process real-event bus + WebSocket connection manager.

Streams real events as they happen: live analysed HTTP requests to this
server, CSV analysis progress, alerts and health. It is not packet
capture of a local network. Redis pub/sub is an optional cross-process
bridge when REDIS_URL is configured.
"""
from __future__ import annotations

import asyncio
import json
import threading
from datetime import datetime, timezone

from fastapi import WebSocket

from app.core.config import settings

CHANNEL = "cyberguard:events"


class EventManager:
    def __init__(self) -> None:
        self.connections: set[WebSocket] = set()
        self.history: list[dict] = []
        self._loop: asyncio.AbstractEventLoop | None = None
        self._redis_thread_started = False

    def make_event(self, event_type: str, message: str, data: dict | None = None) -> dict:
        return {"type": event_type, "message": message, "data": data or {},
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "stream": "real server events (live traffic, analysis progress, alerts)"}

    def set_loop(self, loop) -> None:
        self._loop = loop

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.connections.add(websocket)
        self._loop = asyncio.get_running_loop()
        self._start_redis_bridge()

    def disconnect(self, websocket: WebSocket) -> None:
        self.connections.discard(websocket)

    async def broadcast(self, event: dict) -> None:
        self.history = (self.history + [event])[-100:]
        dead = []
        for ws in list(self.connections):
            try:
                await ws.send_json(event)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)

    def publish(self, event_type: str, message: str, data: dict | None = None) -> dict:
        """Thread-safe publish from sync endpoints; also mirrors to Redis."""
        event = self.make_event(event_type, message, data)
        self.history = (self.history + [event])[-100:]
        if settings.redis_url:
            try:
                import redis

                redis.from_url(settings.redis_url, socket_connect_timeout=1).publish(
                    CHANNEL, json.dumps(event))
            except Exception:
                pass
        if self._loop and self._loop.is_running() and self.connections:
            asyncio.run_coroutine_threadsafe(self.broadcast(event), self._loop)
        return event

    def _start_redis_bridge(self) -> None:
        if self._redis_thread_started or not settings.redis_url:
            return
        self._redis_thread_started = True

        def _listen() -> None:
            try:
                import redis

                pubsub = redis.from_url(settings.redis_url).pubsub()
                pubsub.subscribe(CHANNEL)
                for msg in pubsub.listen():
                    if msg.get("type") == "message" and self._loop and self.connections:
                        try:
                            event = json.loads(msg["data"])
                        except Exception:
                            continue
                        asyncio.run_coroutine_threadsafe(self.broadcast(event), self._loop)
            except Exception:
                pass  # Redis is optional; in-process bus keeps working.

        threading.Thread(target=_listen, daemon=True).start()


manager = EventManager()
