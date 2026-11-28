import type { Line, Method } from "./types";

export function money(x: number): string {
  const r = Math.round(x * 100) / 100;
  return "₹" + (Number.isInteger(r) ? r.toString() : r.toFixed(2));
}

function trim(n: number): string {
  return (Math.round(n * 1000) / 1000).toString();
}

export function qtyText(l: Line): string {
  if (l.amount_based) return `${money(l.line_total)} worth`;
  switch (l.unit) {
    case "kg":
      return l.qty < 1 ? `${trim(l.qty * 1000)} g` : `${trim(l.qty)} kg`;
    case "l":
      return l.qty < 1 ? `${trim(l.qty * 1000)} ml` : `${trim(l.qty)} l`;
    case "bunch":
      return `${trim(l.qty)} bunch`;
    default:
      return `× ${trim(l.qty)}`;
  }
}

/** Speech-to-text provider name for the UI, or null when there is no live text. */
export function sttLabel(stt: string | null | undefined): string | null {
  return stt === "sarvam" ? "Sarvam" : stt === "groq" ? "Groq Whisper" : null;
}
export const NO_STT_HINT = "add SARVAM_API_KEY or GROQ_API_KEY";

export const METHOD_LABEL: Record<Method, string> = {
  upi: "UPI",
  cash: "Cash",
  credit: "Khata",
};

export function time(ts: number): string {
  return new Date(ts * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export function dateTime(ts: number): string {
  return new Date(ts * 1000).toLocaleString([], {
    day: "numeric", month: "short", hour: "2-digit", minute: "2-digit",
  });
}
