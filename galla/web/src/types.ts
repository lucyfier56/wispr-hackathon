export type Color = "blue" | "green" | "orange" | "purple" | "teal" | "pink";
export type Method = "upi" | "cash" | "credit";
export type ReplyLang = "hi-IN" | "en-IN";

export interface Line {
  id: string;
  item_id: string | null;
  name: string;
  qty: number;
  unit: string;
  unit_price: number;
  line_total: number;
  amount_based: boolean;
  confirmed: boolean;
  uncertain: boolean;
  review: boolean;
  heard_as: string | null;
}

export interface Cart {
  id: string;
  letter: string;
  color: Color;
  number: number;
  label: string;
  customer_key: string | null;
  customer_name: string | null;
  state: "open" | "closed";
  lines: Line[];
  total: number;
  total_rounded: number;
  has_uncertain: boolean;
  opened_at: number;
  last_activity: number;
  closed_at: number | null;
  method: Method | null;
}

export interface ClosingCart {
  cart: Cart;
  method: Method;
  customer: string | null;
  total: number;
  at: number;
}

export interface TranscriptLine {
  id: number | string;
  speaker_role: "shop" | "customer" | "unknown";
  customer_key: string | null;
  color: Color | null;
  cart_letter: string | null;
  text: string;
  lang: string | null;
  at: number;
}

export interface PartialLine {
  id: string;
  speaker_role: TranscriptLine["speaker_role"];
  customer_key: string | null;
  text: string;
}

export interface ClarifyOption {
  cart_id: string;
  letter: string;
  color: Color;
  label: string;
  total: number;
}

export interface Clarification {
  id: number;
  kind: "payment" | "utterance" | "close";
  question: string;
  options: ClarifyOption[];
  allow_new: boolean;
  text: string | null;
  amount: number | null;
  created_at: number;
}

export interface Payment {
  id: number;
  amount: number;
  status: "matched" | "ambiguous" | "unmatched" | "pending";
  matched_cart_id: string | null;
  letter: string | null;
  source: string;
  at: number;
}

export interface Summary {
  total: number;
  upi: number;
  cash: number;
  credit: number;
  bills: number;
  unmatched_count: number;
  unmatched_amount: number;
  credit_outstanding: number;
}

export interface Status {
  stt: string;
  stt_key_set: boolean;
  sarvam_key_set: boolean;
  groq_key_set: boolean;
  diarizer: "pyannote" | "speechmatics" | "local";
  pyannote_key_set: boolean;
  speechmatics_key_set: boolean;
  live_mic_ready: boolean;
  voiceprints: boolean;
  voiceprint_error: string;
  shop_enrolled: boolean;
  listening: boolean;
  llm_key_set: boolean;
  parser: string;
  tts: string;
  tts_key_set: boolean;
  elevenlabs_key_set: boolean;
  diarization: boolean;
  pending: { stt: boolean; llm: boolean; tts: boolean; diarization: boolean };
}

export interface DemoState {
  running: boolean;
  scenario: string | null;
  step: number;
  total: number;
  speed: number;
}

export interface Scenario {
  name: string;
  title: string;
  description: string;
  steps: number;
}

export interface Reply {
  key: string;
  text: string;
  text_en: string;
  lang: string;
  kind?: string;
  at: number;
}

export interface Bill {
  id: number;
  cart_id: string;
  letter: string;
  color: Color;
  label: string;
  method: Method;
  customer_id: number | null;
  customer_name: string | null;
  total: number;
  opened_at: number;
  closed_at: number;
  lines: {
    id: number; item_id: string | null; name: string; qty: number; unit: string;
    unit_price: number; line_total: number; amount_based: number;
  }[];
}

export interface Customer {
  id: number;
  name: string;
  balance: number;
  entries: number;
  last_entry_at: number | null;
}

export interface LedgerEntry {
  id: number;
  delta_inr: number;
  kind: string;
  at: number;
  bill_id: number | null;
  letter: string | null;
  total: number | null;
}

export interface Item {
  id: string;
  name_en: string;
  name_hi: string;
  unit: string;
  price_inr: number;
  sold_by: string;
  aliases: string[];
  category: string;
}

export interface Snapshot {
  carts: Cart[];
  focused_cart_id: string | null;
  transcript: TranscriptLine[];
  clarifications: Clarification[];
  payments: Record<string, unknown>[];
  summary: Summary;
  reply_lang: ReplyLang;
  status: Status;
  demo: DemoState;
  scenarios: Scenario[];
  voices: VoiceStatus;
}

export interface EnrolQuality {
  speech_seconds: number;
  pieces: number;
  consistency: number;
  worst?: number;
  recorded_seconds?: number;
  warnings: string[];
}

export interface VoiceStatus {
  ready: boolean;
  error: string;
  shop_enrolled: boolean;
  shop_seconds: number;
  shop_quality: EnrolQuality | null;
  customers: number;
  listening: boolean;
  thresholds: { match: number; new: number };
}

export interface VoiceInfo {
  key: string;
  role: "shop" | "customer";
  label: string;
  clips: number;
  seconds: number;
  last_seen: number;
}

export type SpeakerReason =
  | "match" | "new" | "continued" | "short" | "uncertain" | "ambiguous";

export interface SpeakerDecision {
  role: "shop" | "customer" | "unknown";
  key: string | null;
  label: string;
  reason: SpeakerReason;
  score: number;
  start: number;
  end: number;
  duration: number;
  scores: Record<string, number>;
}

export interface SpeakerSegment extends SpeakerDecision {
  id: number;
  color: Color | null;
  transcribing: boolean;
  text?: string;
  error?: string;
}

export interface LabelResult {
  duration: number;
  segments: SpeakerDecision[];
  speakers: { label: string; key: string | null; clips: number; seconds: number }[];
  shop_enrolled: boolean;
}

export interface MicState {
  source: "mic" | "file" | null;
  level: number;
  speaking: boolean;
  progress: number;
  stt: string | null;
  error: string | null;
  /** live diarizer stream: connecting | live | failed | closed (null when labels are local) */
  diarizer: string | null;
  /** which live diarizer: "pyannote" | "speechmatics" (null when labels are local) */
  diarizerName: string | null;
}

export interface ServerEvent {
  type: string;
  data: any;
}
