import { create } from "zustand";

export type Screen = "counter" | "today" | "khata" | "settings";
export type MicState = "on" | "paused" | "blocked" | "offline" | "nokey" | "demo";
export type SpeakerState = "live" | "connecting" | "off";

export type Sheet =
  | { kind: "whose"; looseId: string }
  | { kind: "payment"; paymentId: string; billIds: string[] }
  | { kind: "check"; paymentId: string }
  | { kind: "line"; billId: string; lineId: string }
  | { kind: "bill"; billId: string }
  | { kind: "billKhata"; billId: string }
  | { kind: "repay"; name: string }
  | { kind: "demo" }
  | { kind: "voice" };

export interface Caption {
  who: string;
  text: string;
  gist?: string;
  muted?: boolean;
  pending?: boolean;
}

export interface Answer {
  k: string;
  big: string;
  s: string;
}

interface UIState {
  screen: Screen;
  khataSel: string | null;
  focus: string | null;
  sheet: Sheet | null;
  caption: Caption | null;
  answer: Answer | null;
  undoBillId: string | null;
  mic: MicState;
  micError: string | null;
  speakers: SpeakerState;
  level: number;
  offlineSince: number | null;
  busy: boolean;
  agentError: string | null;
  set: (p: Partial<UIState>) => void;
}

export const useUI = create<UIState>((set) => ({
  screen: "counter",
  khataSel: null,
  focus: null,
  sheet: null,
  caption: null,
  answer: null,
  undoBillId: null,
  mic: "paused",
  micError: null,
  speakers: "off",
  level: 0,
  offlineSince: null,
  busy: false,
  agentError: null,
  set: (p) => set(p),
}));

export const ui = () => useUI.getState();
export const setUI = (p: Partial<UIState>) => useUI.getState().set(p);
