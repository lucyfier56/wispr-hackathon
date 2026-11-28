// Spoken replies with the browser's own speech synthesis (free, works offline),
// plus a soft chime while items are being added.

let voices: SpeechSynthesisVoice[] = [];

function loadVoices() {
  if (typeof window === "undefined" || !window.speechSynthesis) return;
  voices = window.speechSynthesis.getVoices();
}
if (typeof window !== "undefined" && window.speechSynthesis) {
  loadVoices();
  window.speechSynthesis.onvoiceschanged = loadVoices;
}

function findVoice(lang: string): SpeechSynthesisVoice | undefined {
  const short = lang.slice(0, 2);
  return (
    voices.find((v) => v.lang === lang) ||
    voices.find((v) => v.lang.replace("_", "-").startsWith(short))
  );
}

export function hasVoiceFor(lang: string): boolean {
  loadVoices();
  return !!findVoice(lang);
}

/** Speak `text` in `lang`; if this browser has no voice for it, speak the English version. */
export function speak(text: string, lang: string, textEn: string) {
  if (!window.speechSynthesis) return;
  loadVoices();
  const voice = findVoice(lang);
  const u = new SpeechSynthesisUtterance(voice ? text : textEn);
  if (voice) {
    u.voice = voice;
    u.lang = voice.lang;
  } else {
    const en = findVoice("en-IN") || findVoice("en-US");
    if (en) u.voice = en;
    u.lang = en?.lang || "en-IN";
  }
  u.rate = 1.0;
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(u);
}

let audioCtx: AudioContext | null = null;

export function chime() {
  try {
    audioCtx = audioCtx || new AudioContext();
    const ctx = audioCtx;
    const t = ctx.currentTime;
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = "sine";
    osc.frequency.setValueAtTime(880, t);
    osc.frequency.exponentialRampToValueAtTime(1320, t + 0.08);
    gain.gain.setValueAtTime(0.0001, t);
    gain.gain.exponentialRampToValueAtTime(0.06, t + 0.01);
    gain.gain.exponentialRampToValueAtTime(0.0001, t + 0.18);
    osc.connect(gain).connect(ctx.destination);
    osc.start(t);
    osc.stop(t + 0.2);
  } catch {
    /* audio not available: stay silent */
  }
}
