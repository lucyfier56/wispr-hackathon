/**
 * Browser microphone, as 16 kHz mono 16-bit PCM in ~100 ms chunks.
 * Ported from the upstream galla/ web app (web/src/audio.ts).
 */
export const RATE = 16000;

// Runs on the audio thread. Averages input samples down to 16 kHz (a simple low-pass),
// converts to 16-bit and posts ~100 ms chunks plus a peak level for the meter.
const WORKLET = `
class Down16k extends AudioWorkletProcessor {
  constructor() {
    super();
    this.ratio = sampleRate / ${RATE};
    this.acc = 0; this.n = 0; this.pos = 0;
    this.out = new Int16Array(${RATE / 10}); this.o = 0; this.peak = 0; this.sq = 0;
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
        this.sq += v * v;
        this.out[this.o++] = v < 0 ? v * 32768 : v * 32767;
        if (this.o === this.out.length) {
          const rms = Math.sqrt(this.sq / this.out.length);
          this.port.postMessage({ pcm: this.out.buffer, level: this.peak, rms }, [this.out.buffer]);
          this.out = new Int16Array(${RATE / 10}); this.o = 0; this.peak = 0; this.sq = 0;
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

export interface Chunk {
  pcm: Int16Array;
  level: number;
  rms: number;
}

/** Start the microphone. `onChunk` gets ~100 ms of 16 kHz PCM. */
export async function startMic(onChunk: (c: Chunk) => void): Promise<Mic> {
  if (!navigator.mediaDevices?.getUserMedia) {
    throw Object.assign(new Error("This browser can't use the microphone here (it needs https)."), { name: "NotSupportedError" });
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
  if (ctx.state === "suspended") await ctx.resume().catch(() => undefined);
  const src = ctx.createMediaStreamSource(stream);
  const node = new AudioWorkletNode(ctx, "down16k");
  node.port.onmessage = (e) => onChunk({ pcm: new Int16Array(e.data.pcm as ArrayBuffer), level: e.data.level, rms: e.data.rms });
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

/** The last `seconds` of mic audio, addressable by absolute sample number. */
export class Ring {
  private buf: Int16Array;
  /** Samples written since the mic started. */
  total = 0;
  constructor(seconds = 60) {
    this.buf = new Int16Array(RATE * seconds);
  }
  push(x: Int16Array) {
    const n = this.buf.length;
    for (let i = 0; i < x.length; i++) this.buf[(this.total + i) % n] = x[i];
    this.total += x.length;
  }
  /** Samples [a, b) (clamped to what is still held). */
  slice(a: number, b: number): Int16Array {
    const n = this.buf.length;
    a = Math.max(Math.floor(a), this.total - n, 0);
    b = Math.min(Math.ceil(b), this.total);
    const out = new Int16Array(Math.max(0, b - a));
    for (let i = 0; i < out.length; i++) out[i] = this.buf[(a + i) % n];
    return out;
  }
}

/** 16 kHz mono 16-bit WAV file. */
export function wav(pcm: Int16Array): Blob {
  const h = new DataView(new ArrayBuffer(44));
  const w = (o: number, s: string) => [...s].forEach((c, i) => h.setUint8(o + i, c.charCodeAt(0)));
  w(0, "RIFF");
  h.setUint32(4, 36 + pcm.length * 2, true);
  w(8, "WAVE");
  w(12, "fmt ");
  h.setUint32(16, 16, true);
  h.setUint16(20, 1, true);
  h.setUint16(22, 1, true);
  h.setUint32(24, RATE, true);
  h.setUint32(28, RATE * 2, true);
  h.setUint16(32, 2, true);
  h.setUint16(34, 16, true);
  w(36, "data");
  h.setUint32(40, pcm.length * 2, true);
  return new Blob([h.buffer, pcm.buffer as ArrayBuffer], { type: "audio/wav" });
}
