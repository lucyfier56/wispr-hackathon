"""Demo player: feeds a scripted counter rush through the real pipeline.

Each scenario line carries an exact speaker label (shop, cust1, cust2, ...), which
stands in for speaker separation. Everything after that is the real parser,
cart engine, payment matcher and ledger.
"""
import asyncio
import json
import logging
from pathlib import Path
from typing import List, Optional

from .events import EventBus
from .pipeline import Galla

log = logging.getLogger("galla.demo")
SCENARIOS_DIR = Path(__file__).resolve().parent.parent / "scenarios"


def speaker_of(label: str):
    """'shop' -> ('shop', None); 'cust2' -> ('customer', 'cust2'); else unknown."""
    if label == "shop":
        return "shop", None
    if label.startswith("cust"):
        return "customer", label
    return "unknown", None


class DemoPlayer:
    def __init__(self, galla: Galla, bus: EventBus, scenarios_dir: Path = SCENARIOS_DIR):
        self.galla = galla
        self.bus = bus
        self.dir = scenarios_dir
        self.task: Optional[asyncio.Task] = None
        self.name: Optional[str] = None
        self.step = 0
        self.total = 0
        self.speed = 1.0

    def list(self) -> List[dict]:
        out = []
        for p in sorted(self.dir.glob("*.json")):
            data = json.loads(p.read_text(encoding="utf-8"))
            out.append({"name": p.stem, "title": data.get("title", p.stem),
                        "description": data.get("description", ""),
                        "steps": len(data.get("events", []))})
        return out

    def load(self, name: str) -> dict:
        path = self.dir / f"{Path(name).name}.json"
        if not path.exists():
            raise FileNotFoundError(name)
        return json.loads(path.read_text(encoding="utf-8"))

    @property
    def running(self) -> bool:
        return self.task is not None and not self.task.done()

    def state(self) -> dict:
        return {"running": self.running, "scenario": self.name, "step": self.step,
                "total": self.total, "speed": self.speed}

    async def start(self, name: str, speed: float = 1.0) -> dict:
        scenario = self.load(name)
        await self.stop()
        self.name, self.step = name, 0
        self.total = len(scenario.get("events", []))
        self.speed = max(0.25, min(float(speed or 1.0), 8.0))
        await self.bus.publish(self.galla.reset())
        self.task = asyncio.create_task(self._run(scenario))
        return self.state()

    async def stop(self) -> None:
        if self.running:
            self.task.cancel()
            try:
                await self.task
            except asyncio.CancelledError:
                pass

    async def _run(self, scenario: dict) -> None:
        events = sorted(scenario.get("events", []), key=lambda e: e["t"])
        prev_t = 0.0
        try:
            await self.bus.publish([("demo.state", {**self.state(), "running": True})])
            for i, ev in enumerate(events):
                wait = (ev["t"] - prev_t) / self.speed
                prev_t = ev["t"]
                if ev.get("type") == "payment":
                    if wait > 0:
                        await asyncio.sleep(wait)
                    out = self.galla.process_payment(ev["amount"], source="demo",
                                                     raw_text=f"₹{ev['amount']} received")
                else:
                    role, key = speaker_of(ev.get("speaker", "unknown"))
                    partial_time = min(0.9, max(wait, 0) * 0.6) / 1.0
                    if wait - partial_time > 0:
                        await asyncio.sleep(wait - partial_time)
                    await self._stream_partials(i, role, key, ev["text"], partial_time)
                    out = self.galla.process_utterance(role, ev["text"], key, ev.get("lang"))
                self.step = i + 1
                await self.bus.publish(out + [("demo.state", {**self.state(), "running": True})])
            await asyncio.sleep(0.2)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("demo failed")
        finally:
            self.task = None
            await self.bus.publish([("demo.state", self.state())])

    async def _stream_partials(self, i: int, role: str, key: Optional[str], text: str,
                               duration: float) -> None:
        """Show words appearing, like a live transcript, before the final line."""
        words = text.split()
        if duration <= 0 or len(words) < 2:
            return
        step = duration / len(words)
        for n in range(1, len(words)):
            await self.bus.publish([("transcript.partial", {
                "id": f"demo-{i}", "speaker_role": role, "customer_key": key,
                "text": " ".join(words[:n])})])
            await asyncio.sleep(step)
