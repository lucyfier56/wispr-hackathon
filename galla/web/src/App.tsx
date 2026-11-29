import { useEffect, useState } from "react";
import { api } from "./api";
import { StatusChips } from "./components/Panels";
import { Bills } from "./screens/Bills";
import { Catalog } from "./screens/Catalog";
import { Counter } from "./screens/Counter";
import { Khata } from "./screens/Khata";
import { Settings } from "./screens/Settings";
import { Voices } from "./screens/Voices";
import { useStore } from "./store";
import { connectEvents } from "./ws";

const TABS = [
  { id: "counter", label: "Counter" },
  { id: "bills", label: "Bills" },
  { id: "khata", label: "Khata" },
  { id: "catalog", label: "Catalog" },
  { id: "voices", label: "Voices" },
  { id: "settings", label: "Settings" },
] as const;
type Tab = (typeof TABS)[number]["id"];

function initialTab(): Tab {
  const h = location.hash.replace("#", "");
  return (TABS.find((t) => t.id === h)?.id ?? "counter") as Tab;
}

export default function App() {
  const [tab, setTab] = useState<Tab>(initialTab);
  const openCarts = useStore((s) => s.carts.length);

  useEffect(() => connectEvents(), []);
  useEffect(() => {
    api.catalog()
      .then((items) => useStore.setState({ catalog: Object.fromEntries(items.map((i) => [i.id, i])) }))
      .catch(() => undefined);
  }, []);
  useEffect(() => { history.replaceState(null, "", `#${tab}`); }, [tab]);

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <img src="/favicon.svg" alt="" width={30} height={30} />
          <div>
            <strong>Galla</strong>
            <span>voice billing that listens to the counter</span>
          </div>
        </div>
        <nav className="tabs">
          {TABS.map((t) => (
            <button key={t.id} className={tab === t.id ? "active" : ""} onClick={() => setTab(t.id)}>
              {t.label}
              {t.id === "counter" && openCarts > 0 && <span className="count">{openCarts}</span>}
            </button>
          ))}
        </nav>
        <StatusChips />
      </header>
      <main>
        {tab === "counter" && <Counter />}
        {tab === "bills" && <Bills />}
        {tab === "khata" && <Khata />}
        {tab === "catalog" && <Catalog />}
        {tab === "voices" && <Voices />}
        {tab === "settings" && <Settings />}
      </main>
    </div>
  );
}
