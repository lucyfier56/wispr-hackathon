// The one live audio stream to the server (/ws/audio): either the microphone, or a recording
// played "as if live" so the same speech can be replayed while tuning.
import { RATE, playPcm, startMic, stopPlayback } from "./audio";
import { useStore } from "./store";

let active: { stop: () => void } | null = null;

const ERRORS: Record<string, string> = {
  voiceprints_unavailable: "Voiceprints are not available on the server (see Voices tab).",
};

function setMic(p: Partial<ReturnType<typeof useStore.getState>["mic"]>) {
  useStore.setState((s) => ({ mic: { ...s.mic, ...p } }));
}

function openSocket(): Promise<WebSocket> {
  return new Promise((resolve, reject) => {
    const proto = location.protocol === "https:" ? "wss" : "ws";
    const ws = new WebSocket(`${proto}://${location.host}/ws/audio`);
    ws.binaryType = "arraybuffer";
    ws.onmessage = (m) => {
      try {
        const msg = JSON.parse(m.data);
        if (msg.type === "ready") {
          const remote = msg.diarizer && msg.diarizer !== "local" ? msg.diarizer : null;
          setMic({ stt: msg.stt ?? null, diarizer: remote ? "connecting" : null, diarizerName: remote });
          resolve(ws);
        } else if (msg.type === "error") {
          reject(new Error(ERRORS[msg.code] ?? msg.detail ?? msg.code));
        }
      } catch {
        /* binary or unexpected */
      }
    };
    ws.onerror = () => reject(new Error("Could not connect to the Galla server."));
  });
}

export function isActive(): boolean {
  return active !== null;
}

export function stopListening(): void {
  active?.stop();
  active = null;
}

/** Listen to the microphone until stopListening(). */
export async function startListening(): Promise<void> {
  stopListening();
  setMic({ error: null, source: "mic", level: 0 });
  let ws: WebSocket;
  try {
    ws = await openSocket();
  } catch (e) {
    setMic({ error: (e as Error).message, source: null });
    throw e;
  }
  let mic: { stop: () => void };
  try {
    mic = await startMic(
      (pcm) => ws.readyState === WebSocket.OPEN && ws.send(pcm),
      (level) => setMic({ level }),
    );
  } catch (e) {
    ws.close();
    const msg = (e as Error).name === "NotAllowedError"
      ? "Microphone permission was denied. Allow it in the address bar and try again."
      : (e as Error).message;
    setMic({ error: msg, source: null });
    throw e;
  }
  const stop = () => {
    mic.stop();
    if (ws.readyState === WebSocket.OPEN) ws.send("stop");
    ws.close();
    setMic({ source: null, level: 0 });
  };
  ws.onclose = (e) => {
    mic.stop();
    if (active?.stop === stop) active = null;
    setMic({ source: null, level: 0, ...(e.code === 4000 ? { error: "Another tab took over the mic." } : {}) });
  };
  active = { stop };
}

/** Stream a recording through the live path in real time, optionally playing it aloud. */
export async function replayRecording(pcm: Int16Array, aloud = true): Promise<void> {
  stopListening();
  setMic({ error: null, source: "file", level: 0 });
  let ws: WebSocket;
  try {
    ws = await openSocket();
  } catch (e) {
    setMic({ error: (e as Error).message, source: null });
    throw e;
  }
  const step = RATE / 10;   // 100 ms
  let pos = 0;
  if (aloud) playPcm(pcm);
  const timer = window.setInterval(() => {
    if (ws.readyState !== WebSocket.OPEN) return;
    if (pos >= pcm.length) {
      // a second of silence so the last stretch of speech is closed, then finish
      ws.send(new Int16Array(RATE).buffer);
      stop();
      return;
    }
    const chunk = pcm.slice(pos, pos + step);
    pos += step;
    let peak = 0;
    for (let i = 0; i < chunk.length; i += 8) peak = Math.max(peak, Math.abs(chunk[i]) / 32768);
    setMic({ level: peak, progress: Math.min(1, pos / pcm.length) });
    ws.send(chunk.buffer);
  }, 100);
  const stop = () => {
    window.clearInterval(timer);
    stopPlayback();
    if (ws.readyState === WebSocket.OPEN) {
      ws.send("stop");
      ws.close();
    }
    setMic({ source: null, level: 0, progress: 0 });
  };
  ws.onclose = () => {
    window.clearInterval(timer);
    if (active?.stop === stop) active = null;
    setMic({ source: null, level: 0, progress: 0 });
  };
  active = { stop };
}
