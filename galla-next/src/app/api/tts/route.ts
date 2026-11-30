import { cfg, keys } from "@/lib/server-env";

export const maxDuration = 20;

const LATIN = /[a-z]/i;
const DEVANAGARI = /[ऀ-ॿ]/;

/** Romanised Hindi ("Doodh ka ₹98 aa gaya") reads far better in Devanagari. */
async function toDevanagari(text: string, key: string): Promise<string> {
  try {
    const r = await fetch("https://api.sarvam.ai/transliterate", {
      method: "POST",
      headers: { "api-subscription-key": key, "Content-Type": "application/json" },
      body: JSON.stringify({ input: text, source_language_code: "en-IN", target_language_code: "hi-IN", numerals_format: "international" }),
      signal: AbortSignal.timeout(5000),
    });
    if (!r.ok) return text;
    const b = await r.json();
    return String(b.transliterated_text || text);
  } catch {
    return text;
  }
}

/** Galla's spoken reply: Sarvam bulbul. Returns a WAV; the browser falls back to its own voice on any error. */
export async function POST(req: Request) {
  const key = keys.sarvam();
  if (!key) return Response.json({ error: "SARVAM_API_KEY is not set" }, { status: 503 });
  const { text, lang, speaker }: { text?: string; lang?: string; speaker?: string } = await req.json();
  let t = String(text ?? "").replace(/₹\s?([\d,.]+)/g, "$1 rupaye").trim().slice(0, 400);
  if (!t) return Response.json({ error: "no text" }, { status: 400 });
  const target = lang === "English" ? "en-IN" : "hi-IN";
  if (target === "hi-IN" && LATIN.test(t) && !DEVANAGARI.test(t)) t = await toDevanagari(t, key);
  if (target === "en-IN") t = t.replace(/(\d) rupaye/g, "$1 rupees");
  let r: Response;
  try {
    r = await fetch("https://api.sarvam.ai/text-to-speech", {
      method: "POST",
      headers: { "api-subscription-key": key, "Content-Type": "application/json" },
      body: JSON.stringify({
        text: t,
        target_language_code: target,
        speaker: speaker && /^[a-z]{3,12}$/.test(speaker) ? speaker : cfg.ttsSpeaker(),
        model: cfg.ttsModel(),
        pace: 1.05,
        speech_sample_rate: 22050,
      }),
      signal: AbortSignal.timeout(12000),
    });
  } catch (e) {
    return Response.json({ error: `network: ${String(e)}` }, { status: 502 });
  }
  if (!r.ok) return Response.json({ error: `sarvam ${r.status}: ${(await r.text()).slice(0, 300)}` }, { status: 502 });
  const body = await r.json();
  const b64: string | undefined = body.audios?.[0];
  if (!b64) return Response.json({ error: "no audio" }, { status: 502 });
  return new Response(Buffer.from(b64, "base64"), { headers: { "Content-Type": "audio/wav", "Cache-Control": "no-store" } });
}
