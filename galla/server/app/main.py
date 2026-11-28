"""FastAPI app: REST API, the /ws/events stream, and the built React app on one port."""
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .config import REPLY_LANGS, Settings
from .demo import DemoPlayer
from .events import EventBus
from .pipeline import Galla
from .status import status

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

settings = Settings.from_env()
bus = EventBus()
galla: Galla
demo: DemoPlayer


@asynccontextmanager
async def lifespan(_: FastAPI):
    global galla, demo
    galla = Galla(settings.db_path, settings.reply_lang)
    demo = DemoPlayer(galla, bus)
    logging.getLogger("galla").info("Galla ready: %s", status(settings))
    yield
    await demo.stop()


app = FastAPI(title="Galla", version="0.1.0", lifespan=lifespan)


# --------------------------------------------------------------------------- models
class UtteranceIn(BaseModel):
    speaker_role: Literal["shop", "customer", "unknown"] = "customer"
    customer_key: Optional[str] = None
    text: str = Field(min_length=1, max_length=500)
    lang: Optional[str] = None


class PaymentIn(BaseModel):
    amount_inr: float = Field(gt=0, lt=1_000_000)
    source: str = "simulator"
    raw_text: str = ""


class CloseIn(BaseModel):
    method: Literal["upi", "cash", "credit"]
    customer_name: Optional[str] = None


class LineEditIn(BaseModel):
    qty: Optional[float] = Field(default=None, gt=0)
    confirm: bool = False


class ResolveIn(BaseModel):
    cart_id: str   # an open cart id, or "new"


class AssignIn(BaseModel):
    cart_id: str


class DemoIn(BaseModel):
    scenario: str = "chennai_rush"
    speed: float = 1.0


class SettingsIn(BaseModel):
    reply_lang: Optional[str] = None


async def emit(events):
    await bus.publish(events)
    return {"ok": True, "events": len(events)}


# --------------------------------------------------------------------------- read
@app.get("/api/health")
async def health():
    return {"ok": True}


@app.get("/api/status")
async def get_status():
    return status(settings)


@app.get("/api/state")
async def get_state():
    return {**galla.snapshot(), "status": status(settings), "demo": demo.state(),
            "scenarios": demo.list()}


@app.get("/api/catalog")
async def get_catalog():
    return galla.catalog.to_list()


@app.get("/api/carts")
async def get_carts(state: str = "open"):
    return [c.to_dict() for c in galla.engine.open_carts()] if state == "open" else []


@app.get("/api/bills")
async def get_bills(limit: int = 100):
    return galla.ledger.bills(limit)


@app.get("/api/ledger")
async def get_ledger():
    return galla.ledger.customers()


@app.get("/api/ledger/{customer_id}")
async def get_ledger_entries(customer_id: int):
    return galla.ledger.customer_entries(customer_id)


@app.get("/api/summary/today")
async def get_summary():
    return galla.ledger.today_summary()


@app.get("/api/scenarios")
async def get_scenarios():
    return demo.list()


# --------------------------------------------------------------------------- write
@app.post("/api/utterance")
async def post_utterance(body: UtteranceIn):
    return await emit(galla.process_utterance(body.speaker_role, body.text, body.customer_key,
                                              body.lang))


@app.post("/api/payments/simulate")
async def simulate_payment(body: PaymentIn):
    return await emit(galla.process_payment(body.amount_inr, "simulator", body.raw_text))


@app.post("/api/payments/notify")
async def notify_payment(body: PaymentIn):
    return await emit(galla.process_payment(body.amount_inr, body.source, body.raw_text))


@app.post("/api/payments/{payment_id}/assign")
async def assign_payment(payment_id: int, body: AssignIn):
    events = galla.assign_payment(payment_id, body.cart_id)
    if not events:
        raise HTTPException(404, "payment or cart not found")
    return await emit(events)


@app.post("/api/carts/{cart_id}/close")
async def close_cart(cart_id: str, body: CloseIn):
    if not galla.engine.get(cart_id):
        raise HTTPException(404, "cart not found")
    return await emit(galla.close_cart_manual(cart_id, body.method, body.customer_name))


@app.patch("/api/carts/{cart_id}/lines/{line_id}")
async def edit_line(cart_id: str, line_id: str, body: LineEditIn):
    events = galla.edit_line(cart_id, line_id, qty=body.qty, confirm=body.confirm)
    if not events:
        raise HTTPException(404, "line not found")
    return await emit(events)


@app.delete("/api/carts/{cart_id}/lines/{line_id}")
async def delete_line(cart_id: str, line_id: str):
    events = galla.edit_line(cart_id, line_id, remove=True)
    if not events:
        raise HTTPException(404, "line not found")
    return await emit(events)


@app.post("/api/clarify/{clar_id}/resolve")
async def resolve(clar_id: int, body: ResolveIn):
    events = galla.resolve_clarification(clar_id, body.cart_id)
    if not events:
        raise HTTPException(404, "question not found")
    return await emit(events)


@app.post("/api/demo/start")
async def demo_start(body: DemoIn):
    try:
        return await demo.start(body.scenario, body.speed)
    except FileNotFoundError:
        raise HTTPException(404, f"scenario {body.scenario!r} not found")


@app.post("/api/demo/stop")
async def demo_stop():
    await demo.stop()
    return demo.state()


@app.post("/api/reset")
async def reset():
    await demo.stop()
    return await emit(galla.reset())


@app.post("/api/settings")
async def post_settings(body: SettingsIn):
    if body.reply_lang:
        if body.reply_lang not in REPLY_LANGS:
            raise HTTPException(400, f"reply_lang must be one of {REPLY_LANGS}")
        galla.set_reply_lang(body.reply_lang)
    await bus.publish([("settings", {"reply_lang": galla.reply_lang})])
    return {"reply_lang": galla.reply_lang}


# --------------------------------------------------------------------------- live
@app.websocket("/ws/events")
async def ws_events(ws: WebSocket):
    await ws.accept()
    bus.add(ws)
    try:
        await ws.send_json({"type": "hello", "data": {"status": status(settings)}})
        while True:
            await ws.receive_text()   # the client only listens; keeps the socket open
    except WebSocketDisconnect:
        pass
    finally:
        bus.remove(ws)


@app.websocket("/ws/audio")
async def ws_audio(ws: WebSocket):
    """Live mic. Speech-to-text is not wired in this build, so say why and close."""
    await ws.accept()
    s = status(settings)
    code = "not_ready" if s["stt_key_set"] else "key_not_set"
    await ws.send_json({"type": "error", "code": code, "provider": "sarvam"})
    await ws.close()


# --------------------------------------------------------------------------- web app
if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
else:
    @app.get("/")
    async def root():
        return JSONResponse({"message": "Galla API is running. Build the web app "
                                        "(see README) or use `npm run dev` in web/."})
