import { cfg, keys } from "@/lib/server-env";

export const maxDuration = 30;

const MAX_BYTES = 16000 * 2 * 20 + 1024; // 20 s of 16 kHz 16-bit mono WAV
const MAX_TERMS = 50; // Sarvam's limit, 64 characters each

/**
 * One clip of counter speech in (16 kHz WAV, already cut per speaker in the browser),
 * romanised text out. Sarvam saaras (translit mode) with spelling hints: khata names
 * first, then the items' spoken names. Same call as the upstream galla/ app's SarvamSTT.
 */
export async function POST(req: Request) {
  const key = keys.sarvam();
  if (!key) return Response.json({ error: "SARVAM_API_KEY is not set" }, { status: 503 });
  const form = await req.formData();
  const file = form.get("file");
  if (!(file instanceof Blob) || file.size < 100) return Response.json({ error: "no audio" }, { status: 400 });
  if (file.size > MAX_BYTES) return Response.json({ error: "clip too long" }, { status: 413 });
  let terms: string[] = [];
  try {
    terms = JSON.parse(String(form.get("keyterms") ?? "[]"));
  } catch {
    /* no hints */
  }
  terms = [...new Set(terms.filter((t) => typeof t === "string" && t.trim()).map((t) => t.trim().slice(0, 64)))].slice(0, MAX_TERMS);

  const model = cfg.sarvamModel();
  const out = new FormData();
  out.append("file", file, "clip.wav");
  out.append("model", model);
  out.append("mode", cfg.sarvamMode());
  const lang = cfg.sarvamLang();
  if (lang && lang !== "unknown") out.append("language_code", lang);
  if (terms.length && model === "saaras:v4") out.append("keyterms", JSON.stringify(terms));

  const t0 = Date.now();
  let r: Response;
  try {
    r = await fetch("https://api.sarvam.ai/speech-to-text", {
      method: "POST",
      headers: { "api-subscription-key": key },
      body: out,
      signal: AbortSignal.timeout(15000),
    });
  } catch (e) {
    return Response.json({ error: `network: ${String(e)}` }, { status: 502 });
  }
  if (!r.ok) return Response.json({ error: `sarvam ${r.status}: ${(await r.text()).slice(0, 300)}` }, { status: 502 });
  const body = await r.json();
  return Response.json({
    text: String(body.transcript ?? "").trim(),
    lang: body.language_code ?? null,
    ms: Date.now() - t0,
  });
}
