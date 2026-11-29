import type {
  Bill, Customer, EnrolQuality, Item, LabelResult, LedgerEntry, Method, ReplyLang, Snapshot,
  VoiceInfo, VoiceStatus,
} from "./types";

async function call<T>(path: string, method = "GET", body?: unknown): Promise<T> {
  const res = await fetch(path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    const detail = await res.text().catch(() => "");
    throw new Error(`${method} ${path} failed: ${res.status} ${detail}`);
  }
  return res.json() as Promise<T>;
}

async function sendPcm<T>(path: string, pcm: Int16Array): Promise<T> {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/octet-stream" },
    body: pcm.buffer.slice(pcm.byteOffset, pcm.byteOffset + pcm.byteLength) as ArrayBuffer,
  });
  if (!res.ok) {
    let detail = `${res.status}`;
    try {
      detail = (await res.json()).detail ?? detail;
    } catch {
      /* not json */
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  state: () => call<Snapshot>("/api/state"),
  startDemo: (scenario: string, speed: number) =>
    call("/api/demo/start", "POST", { scenario, speed }),
  stopDemo: () => call("/api/demo/stop", "POST"),
  reset: () => call("/api/reset", "POST"),
  simulatePayment: (amount_inr: number) =>
    call("/api/payments/simulate", "POST", { amount_inr }),
  assignPayment: (paymentId: number, cart_id: string) =>
    call(`/api/payments/${paymentId}/assign`, "POST", { cart_id }),
  utterance: (speaker_role: string, text: string, customer_key: string | null) =>
    call("/api/utterance", "POST", { speaker_role, text, customer_key }),
  resolve: (clarId: number, cart_id: string) =>
    call(`/api/clarify/${clarId}/resolve`, "POST", { cart_id }),
  closeCart: (cartId: string, method: Method, customer_name?: string) =>
    call(`/api/carts/${cartId}/close`, "POST", { method, customer_name }),
  confirmLine: (cartId: string, lineId: string) =>
    call(`/api/carts/${cartId}/lines/${lineId}`, "PATCH", { confirm: true }),
  setLineQty: (cartId: string, lineId: string, qty: number) =>
    call(`/api/carts/${cartId}/lines/${lineId}`, "PATCH", { qty }),
  removeLine: (cartId: string, lineId: string) =>
    call(`/api/carts/${cartId}/lines/${lineId}`, "DELETE"),
  bills: () => call<Bill[]>("/api/bills"),
  ledger: () => call<Customer[]>("/api/ledger"),
  ledgerEntries: (customerId: number) => call<LedgerEntry[]>(`/api/ledger/${customerId}`),
  catalog: () => call<Item[]>("/api/catalog"),
  setReplyLang: (reply_lang: ReplyLang) => call("/api/settings", "POST", { reply_lang }),
  voices: () => call<VoiceStatus & { voices: VoiceInfo[] }>("/api/voices"),
  enroll: (pcm: Int16Array) =>
    sendPcm<VoiceStatus & { quality: EnrolQuality }>("/api/voices/enroll", pcm),
  forgetShop: () => call<VoiceStatus>("/api/voices/shop", "DELETE"),
  resetVoices: () => call<VoiceStatus>("/api/voices/reset", "POST"),
  labelRecording: (pcm: Int16Array) => sendPcm<LabelResult>("/api/voices/label", pcm),
};
