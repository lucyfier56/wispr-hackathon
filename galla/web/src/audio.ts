// Browser audio for the speaker layer: everything leaves here as 16 kHz mono 16-bit PCM.

export const RATE = 16000;

// Runs on the audio thread. Averages input samples down to 16 kHz (a simple low-pass),
// converts to 16-bit and posts ~100 ms chunks plus a level for the meter.
const WORKLET = `
class Down16k extends AudioWorkletProcessor {
  constructor() {
    super();
    this.ratio = sampleRate / ${RATE};
    this.acc = 0; this.n = 0; this.pos = 0;
    this.out = new Int16Array(${RATE / 10}); this.o = 0; this.peak = 0;
  }
  process(inputs) {
    const ch = inputs[0] && inputs[0][0];
    if (!ch) return true;
    for (let i = 0; i < ch.length; i++) {
      this.acc += ch[i]; this.n++; this.pos += 1;
      if (this.pos >= this.ratio) {
        this.pos -= this.ratio;
        const v = Math.max(-1, Math.min(1, this.acc / this.n));
        this.acc = 0; this.n = 0;
        this.peak = Math.max(this.peak, Math.abs(v));
        this.out[this.o++] = v < 0 ? v * 32768 : v * 32767;
        if (this.o === this.out.length) {
          this.port.postMessage({ pcm: this.out.buffer, level: this.peak }, [this.out.buffer]);
          this.out = new Int16Array(${RATE / 10}); this.o = 0; this.peak = 0;
        }
      }
    }
    return true;
  }
}
registerProcessor("down16k", Down16k);
`;

export interface Mic {
  stop: () => void;
}

/** Start the microphone. `onChunk` gets ~100 ms of 16 kHz PCM; `onLevel` a 0-1 peak. */
export async function startMic(
  onChunk: (pcm: ArrayBuffer) => void,
  onLevel?: (level: number) => void,
): Promise<Mic> {
  if (!navigator.mediaDevices?.getUserMedia) {
    throw new Error("This browser can't use the microphone here. Open Galla at http://localhost:8000.");
  }
  const stream = await navigator.mediaDevices.getUserMedia({
    audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true },
  });
  const ctx = new AudioContext();
  const url = URL.createObjectURL(new Blob([WORKLET], { type: "application/javascript" }));
  try {
    await ctx.audioWorklet.addModule(url);
  } finally {
    URL.revokeObjectURL(url);
  }
  // Chrome starts an AudioContext paused when the click that asked for it is more than a
  // few seconds old (e.g. the user took a while on the permission prompt). Resume it.
  if (ctx.state === "suspended") await ctx.resume().catch(() => undefined);
  const src = ctx.createMediaStreamSource(stream);
  const node = new AudioWorkletNode(ctx, "down16k");
  node.port.onmessage = (e) => {
    onChunk(e.data.pcm as ArrayBuffer);
    onLevel?.(e.data.level as number);
  };
  src.connect(node);
  // The node must reach the destination to keep running; a muted gain keeps it silent.
  const mute = ctx.createGain();
  mute.gain.value = 0;
  node.connect(mute).connect(ctx.destination);
  return {
    stop: () => {
      node.port.onmessage = null;
      stream.getTracks().forEach((t) => t.stop());
      ctx.close().catch(() => undefined);
    },
  };
}

/** Record from the mic into one buffer (for enrolment). */
export async function recordMic(onLevel?: (level: number) => void) {
  const chunks: Int16Array[] = [];
  const mic = await startMic((pcm) => chunks.push(new Int16Array(pcm)), onLevel);
  return {
    seconds: () => chunks.reduce((n, c) => n + c.length, 0) / RATE,
    stop: (): Int16Array => {
      mic.stop();
      return concat(chunks);
    },
  };
}

export function concat(chunks: Int16Array[]): Int16Array {
  const out = new Int16Array(chunks.reduce((n, c) => n + c.length, 0));
  let o = 0;
  for (const c of chunks) {
    out.set(c, o);
    o += c.length;
  }
  return out;
}

/** Decode any audio file the browser understands (m4a, mp3, wav, webm...) to 16 kHz PCM. */
export async function decodeFile(file: File): Promise<Int16Array> {
  const bytes = await file.arrayBuffer();
  const probe = new AudioContext();
  let decoded: AudioBuffer;
  try {
    decoded = await probe.decodeAudioData(bytes);
  } finally {
    probe.close().catch(() => undefined);
  }
  const frames = Math.ceil(decoded.duration * RATE);
  const off = new OfflineAudioContext(1, frames, RATE);   // mixes to mono and resamples
  const src = off.createBufferSource();
  src.buffer = decoded;
  src.connect(off.destination);
  src.start();
  const out = (await off.startRendering()).getChannelData(0);
  const pcm = new Int16Array(out.length);
  for (let i = 0; i < out.length; i++) {
    const v = Math.max(-1, Math.min(1, out[i]));
    pcm[i] = v < 0 ? v * 32768 : v * 32767;
  }
  return pcm;
}

let player: AudioContext | null = null;
let playing: AudioBufferSourceNode | null = null;

/** Play part of a 16 kHz PCM buffer (seconds). Stops anything already playing. */
export function playPcm(pcm: Int16Array, start = 0, end = pcm.length / RATE): void {
  stopPlayback();
  player ??= new AudioContext();
  if (player.state === "suspended") player.resume().catch(() => undefined);
  const a = Math.max(0, Math.floor(start * RATE));
  const b = Math.min(pcm.length, Math.ceil(end * RATE));
  if (b <= a) return;
  const buf = player.createBuffer(1, b - a, RATE);
  const ch = buf.getChannelData(0);
  for (let i = a; i < b; i++) ch[i - a] = pcm[i] / 32768;
  const src = player.createBufferSource();
  src.buffer = buf;
  src.connect(player.destination);
  src.start();
  playing = src;
}

export function stopPlayback(): void {
  try {
    playing?.stop();
  } catch {
    /* already stopped */
  }
  playing = null;
}
