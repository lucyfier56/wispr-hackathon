"""Broadcasts pipeline events to every browser connected on /ws/events."""
import json
import logging
from typing import Iterable, Set, Tuple

from fastapi import WebSocket

log = logging.getLogger("galla.events")


class EventBus:
    def __init__(self) -> None:
        self.clients: Set[WebSocket] = set()

    def add(self, ws: WebSocket) -> None:
        self.clients.add(ws)

    def remove(self, ws: WebSocket) -> None:
        self.clients.discard(ws)

    async def publish(self, events: Iterable[Tuple[str, dict]]) -> None:
        for etype, data in events:
            msg = json.dumps({"type": etype, "data": data}, ensure_ascii=False, default=str)
            for ws in list(self.clients):
                try:
                    await ws.send_text(msg)
                except Exception:   # client went away mid-send
                    log.debug("dropping websocket client")
                    self.clients.discard(ws)
