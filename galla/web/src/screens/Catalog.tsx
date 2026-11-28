import { useMemo, useState } from "react";
import { money } from "../format";
import { useStore } from "../store";

const UNIT: Record<string, string> = { kg: "per kg", l: "per litre", pack: "per pack", pcs: "each", bunch: "per bunch" };

export function Catalog() {
  const catalog = useStore((s) => s.catalog);
  const [q, setQ] = useState("");
  const items = useMemo(() => {
    const all = Object.values(catalog);
    const needle = q.trim().toLowerCase();
    if (!needle) return all;
    return all.filter((i) => [i.name_en, i.name_ta, i.name_hi, ...i.aliases]
      .some((s) => s.toLowerCase().includes(needle)));
  }, [catalog, q]);

  return (
    <div className="screen">
      <h1>Catalog <span className="sub">{Object.keys(catalog).length} items · read-only in this build</span></h1>
      <input className="search" placeholder="Search in English, Tamil or Hindi…" value={q}
        onChange={(e) => setQ(e.target.value)} />
      <table className="catalog">
        <thead>
          <tr><th>Item</th><th>Tamil</th><th>Hindi</th><th>Price</th><th>Words Galla listens for</th></tr>
        </thead>
        <tbody>
          {items.map((i) => (
            <tr key={i.id}>
              <td><strong>{i.name_en}</strong><small>{i.category}</small></td>
              <td lang="ta">{i.name_ta}</td>
              <td lang="hi">{i.name_hi}</td>
              <td className="num">{money(i.price_inr)} <small>{i.sold_by === "amount" ? "sold by amount" : UNIT[i.unit] ?? i.unit}</small></td>
              <td className="aliases">{i.aliases.join(", ")}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
