"""FastAPI app: REST API, the /ws/events stream, the /ws/audio mic stream, and the built
React app on one port."""
import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .config import REPLY_LANGS, Settings
from .demo import DemoPlayer
from .events import EventBus
from .pipeline import Galla
from .speaker import LiveListener, Thresholds, VoiceService
from .speaker.models import SAMPLE_RATE, pcm16_to_float
from .speaker import speechmatics_live as sm
from .speaker.pyannote_live import PyannoteLive
from .nlu.romanize import Romanizer
from .status import diarizer, status, stt_provider
from .stt import MAX_NAMES, GroqWhisperSTT, SarvamSTT, describe_stt, keyterm_list
from .nlu.llm_parser import GROQ_MODELS, LLMParser
from .bench import LineRecorder

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

settings = Settings.from_env()
bus = EventBus()
galla: Galla
demo: DemoPlayer
voices: VoiceService
live: Optional[WebSocket] = None          # the one active mic stream
MAX_UPLOAD_S = 15 * 60                    # longest recording accepted for enrol / test


def full_status() -> dict:
    return status(settings, voices.status())


def make_diarizer():
    """The live speaker labeller for one mic session, or None for local voiceprints only."""
    kind = diarizer(settings)
    if kind == "pyannote":
        return PyannoteLive(settings.pyannoteai_api_key, publish=bus.publish)
    if kind == "speechmatics":
        return sm.SpeechmaticsLive(settings.speechmatics_api_key, settings.speechmatics_lang,
                                   settings.speechmatics_model,
                                   sm.load_shop_ids(settings.data_dir), publish=bus.publish,
                                   sensitivity=settings.speechmatics_sensitivity,
                                   prefer_current=settings.speechmatics_prefer_current,
                                   max_delay=settings.speechmatics_max_delay)
    return None


def make_stt():
    provider = stt_provider(settings)
    if provider == "groq":
        return GroqWhisperSTT(settings.groq_api_key, settings.groq_stt_model,
                              settings.groq_stt_lang, Romanizer.for_catalog(galla.catalog))
    if provider == "sarvam":
        def terms():          # read per clip, so a new khata name helps from the next line
            return keyterm_list(galla.catalog, galla.ledger.recent_names(MAX_NAMES))
        return SarvamSTT(settings.sarvam_api_key, settings.sarvam_stt_mode,
                         settings.sarvam_stt_lang, terms,
                         romanize=Romanizer.for_catalog(galla.catalog))
    return None


@asynccontextmanager
async def lifespan(_: FastAPI):
    global galla, demo, voices
    galla = Galla(settings.db_path, settings.reply_lang)
    if settings.llm_api_key and settings.llm_model:
        extra = GROQ_MODELS if "api.groq.com" in settings.llm_base_url else ()
        galla.llm = LLMParser(settings.llm_base_url, settings.llm_api_key, galla.catalog,
                              [settings.llm_model, *extra], mentions=galla.parser.items_in)
    demo = DemoPlayer(galla, bus)
    voices = VoiceService(settings.speaker_model_dir, settings.data_dir,
                          Thresholds(match=settings.speaker_match, new=settings.speaker_new,
                                     vad_threshold=settings.speaker_vad_threshold,
                                     max_line_s=settings.speaker_max_line_s))
    logging.getLogger("galla").info("Galla ready: %s", full_status())
    yield
    await demo.stop()
    if galla.llm:
        await galla.llm.aclose()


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
    scenario: str = "kirana_rush"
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
    return full_status()


@app.get("/api/state")
async def get_state():
    return {**galla.snapshot(), "status": full_status(), "demo": demo.state(),
            "scenarios": demo.list(), "voices": voices.status()}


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
    return await emit(await galla.process_utterance_async(body.speaker_role, body.text,
                                                          body.customer_key, body.lang))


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
    voices.gallery.reset_customers()      # keeps the shopkeeper's voice
    return await emit(galla.reset() + [("voices.updated", voices.status())])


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
        await ws.send_json({"type": "hello", "data": {"status": full_status()}})
        while True:
            await ws.receive_text()   # the client only listens; keeps the socket open
    except WebSocketDisconnect:
        pass
    finally:
        bus.remove(ws)


@app.websocket("/ws/audio")
async def ws_audio(ws: WebSocket):
    """Live mic: the browser sends 16 kHz mono 16-bit PCM as binary messages (about 100 ms
    each). Each stretch of speech gets a speaker label; with SARVAM_API_KEY it is also
    transcribed and goes into the carts as that speaker. One mic at a time."""
    global live
    await ws.accept()
    if not voices.ready:
        await ws.send_json({"type": "error", "code": "voiceprints_unavailable",
                            "detail": voices.error})
        await ws.close()
        return
    if live is not None:                   # a new mic takes over from the old one
        try:
            await live.close(code=4000)
        except Exception:
            pass
    live = ws
    stt = make_stt()
    pya = make_diarizer()
    if pya:
        await pya.start()            # connects in the background (~4 s); local labels until then
    dname = pya.name if pya else "local"
    recorder = None
    if settings.bench_record:          # BENCH_RECORD=1: keep this session for the test bench
        try:
            recorder = LineRecorder(settings.bench_dir, {
                "source": "mic", "stt": describe_stt(stt), "diarizer": dname,
                "diarizer_shop_enrolled": bool(getattr(pya, "shop_ids", None)),
                "diarizer_config": {k: getattr(pya, k) for k in
                                    ("sensitivity", "prefer_current", "max_delay")
                                    if hasattr(pya, k)},
                "split_speakers": settings.speaker_split,
                "max_line_s": settings.speaker_max_line_s,
                "shop_enrolled": voices.gallery.shop is not None})
        except OSError as exc:
            logging.getLogger("galla").warning("test bench recording is off: %s", exc)
    listener = LiveListener(voices, galla, bus.publish, stt, diarizer=pya, recorder=recorder,
                            split_speakers=settings.speaker_split)
    voices.listening = True
    await bus.publish([("mic.state", {"listening": True, "stt": stt.name if stt else None,
                                      "diarizer": dname,
                                      "bench": recorder.name if recorder else None}),
                       ("voices.updated", voices.status())])
    await ws.send_json({"type": "ready", "stt": stt.name if stt else None,
                        "diarizer": dname,
                        "shop_enrolled": voices.gallery.shop is not None,
                        "sample_rate": SAMPLE_RATE})
    try:
        while True:
            msg = await ws.receive()
            if msg["type"] == "websocket.disconnect":
                break
            if msg.get("bytes"):
                await listener.feed(msg["bytes"])
            elif msg.get("text") == "stop":
                break
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        await listener.close()
        if stt:
            await stt.aclose()
        if live is ws:
            live = None
            voices.listening = False
            await bus.publish([("mic.state", {"listening": False}),
                               ("voices.updated", voices.status())])


# --------------------------------------------------------------------------- voices
async def read_pcm(request: Request):
    body = await request.body()
    if len(body) > MAX_UPLOAD_S * SAMPLE_RATE * 2:
        raise HTTPException(413, f"recording longer than {MAX_UPLOAD_S // 60} minutes")
    if len(body) < SAMPLE_RATE * 2:
        raise HTTPException(400, "send at least 1 second of 16 kHz mono 16-bit PCM")
    return pcm16_to_float(body)


def need_voices():
    if not voices.ready:
        raise HTTPException(503, f"voiceprints unavailable: {voices.error}")


@app.get("/api/voices")
async def get_voices():
    return {**voices.status(), "voices": voices.voices()}


@app.post("/api/voices/enroll")
async def enroll_shop(request: Request):
    """Body: raw 16 kHz mono 16-bit PCM of the shopkeeper talking alone for 30-60 s."""
    need_voices()
    samples = await read_pcm(request)
    try:
        quality = await asyncio.to_thread(voices.enroll, samples)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    await bus.publish([("voices.updated", voices.status())])
    if settings.speechmatics_api_key:
        asyncio.create_task(enroll_speechmatics(samples))
    return {**voices.status(), "quality": quality}


async def enroll_speechmatics(samples) -> None:
    """Also teach Speechmatics the shopkeeper's voice, so its live labels name them."""
    log = logging.getLogger("galla")
    try:
        ids = await sm.enroll(settings.speechmatics_api_key, samples, settings.speechmatics_lang,
                              settings.speechmatics_model)
        sm.save_shop_ids(settings.data_dir, ids, settings.speechmatics_lang)
        log.info("shopkeeper enrolled with Speechmatics (%d identifiers)", len(ids))
    except Exception as exc:
        log.warning("Speechmatics enrolment failed: %s", exc)


@app.delete("/api/voices/shop")
async def forget_shop():
    need_voices()
    voices.forget_shop()
    sm.forget_shop_ids(settings.data_dir)
    await bus.publish([("voices.updated", voices.status())])
    return voices.status()


@app.post("/api/voices/reset")
async def reset_voices():
    voices.gallery.reset_customers()
    await bus.publish([("voices.updated", voices.status())])
    return voices.status()


@app.post("/api/voices/label")
async def label_recording(request: Request):
    """Body: raw 16 kHz mono 16-bit PCM. Returns who spoke when; doesn't touch the carts."""
    need_voices()
    samples = await read_pcm(request)
    return await asyncio.to_thread(voices.label_recording, samples)


# --------------------------------------------------------------------------- web app
if STATIC_DIR.exists():
    app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
else:
    @app.get("/")
    async def root():
        return JSONResponse({"message": "Galla API is running. Build the web app "
                                        "(see README) or use `npm run dev` in web/."})
