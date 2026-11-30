/** Server-only settings. Keys come from the environment (.env.local on the VM) and never reach the browser. */
import "server-only";

const env = (k: string, d = "") => (process.env[k] ?? d).split(" #")[0].trim() || d;
/** A key left at its .env.example placeholder ("your-...-key") counts as not set. */
const key = (k: string) => {
  const v = env(k);
  return /^your-.*-key$/i.test(v) ? "" : v;
};

export const keys = {
  sarvam: () => key("SARVAM_API_KEY"),
  speechmatics: () => key("SPEECHMATICS_API_KEY"),
  gateway: () => key("AI_GATEWAY_API_KEY") || env("VERCEL_OIDC_TOKEN"),
};

export const cfg = {
  sarvamModel: () => env("SARVAM_STT_MODEL", "saaras:v4"),
  sarvamMode: () => env("SARVAM_STT_MODE", "translit"),
  sarvamLang: () => env("SARVAM_STT_LANG", "hi-IN"),
  ttsModel: () => env("SARVAM_TTS_MODEL", "bulbul:v3"),
  ttsSpeaker: () => env("SARVAM_TTS_SPEAKER", "priya"),
  smLang: () => env("SPEECHMATICS_LANG", "hi"),
  smModel: () => env("SPEECHMATICS_MODEL", "enhanced"),
  smUrl: () => env("SPEECHMATICS_RT_URL", "wss://eu2.rt.speechmatics.com/v2"),
  smSensitivity: () => Number(env("SPEECHMATICS_SENSITIVITY", "0.7")) || 0.7,
  smMaxDelay: () => Number(env("SPEECHMATICS_MAX_DELAY", "0.7")) || 0.7,
  model: () => env("GALLA_MODEL", "deepseek/deepseek-v4.1-flash"),
};
