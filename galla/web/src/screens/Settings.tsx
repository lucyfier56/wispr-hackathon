import { api } from "../api";
import { hasVoiceFor, speak } from "../speech";
import { useStore } from "../store";
import type { ReplyLang } from "../types";

const LANGS: { value: ReplyLang; label: string; sample: string; sample_en: string }[] = [
  { value: "hi-IN", label: "हिन्दी Hindi", sample: "कार्ट A, ₹98 मिल गए।", sample_en: "Cart A, ₹98 received." },
  { value: "en-IN", label: "English", sample: "Cart A, ₹98 received.", sample_en: "Cart A, ₹98 received." },
];

const KEYS = [
  { env: "SARVAM_API_KEY", what: "Live mic speech-to-text, best for Hindi (speaker labels work without it)", flag: "sarvam_key_set" },
  { env: "GROQ_API_KEY", what: "Free alternative speech-to-text: Whisper on Groq (20 clips/min, Hindi less accurate)", flag: "groq_key_set" },
  { env: "PYANNOTEAI_API_KEY", what: "Live speaker separation by pyannoteAI streaming (Live-1); the local voiceprint still names the shopkeeper", flag: "pyannote_key_set" },
  { env: "SPEECHMATICS_API_KEY", what: "Live speaker labels by Speechmatics, which also recognises the enrolled shopkeeper (DIARIZER=speechmatics; $100 free credit)", flag: "speechmatics_key_set" },
  { env: "LLM_API_KEY + LLM_MODEL", what: "LLM reads each line into cart actions (on Groq the GROQ_API_KEY is reused; rules are the backup)", flag: "llm_key_set" },
  { env: "ELEVENLABS_API_KEY", what: "Not needed: speakers are told apart on this laptop", flag: "elevenlabs_key_set" },
] as const;

export function Settings() {
  const { replyLang, ttsOn, chimeOn, speed, status, setPrefs } = useStore();
  const voiceOk = hasVoiceFor(replyLang);
  return (
    <div className="screen settings">
      <h1>Settings</h1>

      <section className="panel">
        <h2>Reply language</h2>
        <div className="radio-row">
          {LANGS.map((l) => (
            <label key={l.value} className={replyLang === l.value ? "active" : ""}>
              <input type="radio" name="lang" checked={replyLang === l.value}
                onChange={() => api.setReplyLang(l.value)} />
              {l.label}
              <button className="link" onClick={(e) => { e.preventDefault(); speak(l.sample, l.value, l.sample_en); }}>
                ▶ hear
              </button>
            </label>
          ))}
        </div>
        {!voiceOk && ttsOn && (
          <p className="warn">This browser has no {replyLang} voice installed, so replies are spoken in English.
            The written reply is still in your language.</p>
        )}
      </section>

      <section className="panel">
        <h2>Sound</h2>
        <label className="toggle"><input type="checkbox" checked={ttsOn}
          onChange={(e) => setPrefs({ ttsOn: e.target.checked })} /> Speak replies</label>
        <label className="toggle"><input type="checkbox" checked={chimeOn}
          onChange={(e) => setPrefs({ chimeOn: e.target.checked })} /> Soft chime when items are added</label>
        <label className="toggle">Demo speed
          <select value={speed} onChange={(e) => setPrefs({ speed: Number(e.target.value) })}>
            {[0.5, 1, 1.5, 2, 3].map((v) => <option key={v} value={v}>{v}×</option>)}
          </select>
        </label>
      </section>

      <section className="panel">
        <h2>API keys</h2>
        <p className="hint">Galla runs fully without keys. Keys go in a <code>.env</code> file next to
          <code>docker-compose.yml</code> (copy <code>.env.example</code>), then restart.</p>
        <ul className="keys">
          {KEYS.map((k) => {
            const set = status ? Boolean(status[k.flag]) : false;
            return (
              <li key={k.env}>
                <code>{k.env}</code>
                <span>{k.what}</span>
                <span className={`chip ${set ? "pending" : "off"}`}>{set ? "key set" : "key not set"}</span>
              </li>
            );
          })}
        </ul>
      </section>
    </div>
  );
}
