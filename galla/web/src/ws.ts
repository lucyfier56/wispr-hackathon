import { useStore } from "./store";

// One live connection to /ws/events. On every (re)connect we load a fresh snapshot,
// then apply events as they arrive.
export function connectEvents() {
  let retry = 500;
  let socket: WebSocket | null = null;

  const open = () => {
    const proto = location.protocol === "https:" ? "wss" : "ws";
    socket = new WebSocket(`${proto}://${location.host}/ws/events`);
    socket.onopen = () => {
      retry = 500;
      useStore.getState().setConnected(true);
      useStore.getState().refresh().catch(() => undefined);
    };
    socket.onmessage = (msg) => {
      try {
        useStore.getState().handle(JSON.parse(msg.data));
      } catch (err) {
        console.error("bad event", err);
      }
    };
    socket.onclose = () => {
      useStore.getState().setConnected(false);
      window.setTimeout(open, retry);
      retry = Math.min(retry * 2, 5000);
    };
  };
  open();
  return () => socket?.close();
}
