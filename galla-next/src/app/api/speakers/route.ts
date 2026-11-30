import { connection } from "next/server";
import { cfg, keys } from "@/lib/server-env";

/**
 * A short-lived Speechmatics realtime key, so the browser can stream the mic straight to
 * Speechmatics for speaker labels while the real key stays on the server.
 */
export async function POST() {
  const key = keys.speechmatics();
  if (!key) return Response.json({ error: "SPEECHMATICS_API_KEY is not set" }, { status: 503 });
  let r: Response;
  try {
    r = await fetch("https://mp.speechmatics.com/v1/api_keys?type=rt", {
      method: "POST",
      headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
      body: JSON.stringify({ ttl: 3600 }),
      signal: AbortSignal.timeout(10000),
    });
  } catch (e) {
    return Response.json({ error: `network: ${String(e)}` }, { status: 502 });
  }
  if (!r.ok) return Response.json({ error: `speechmatics ${r.status}: ${(await r.text()).slice(0, 300)}` }, { status: 502 });
  const body = await r.json();
  return Response.json({
    token: body.key_value,
    url: cfg.smUrl(),
    language: cfg.smLang(),
    model: cfg.smModel(),
    sensitivity: cfg.smSensitivity(),
    maxDelay: cfg.smMaxDelay(),
  });
}
