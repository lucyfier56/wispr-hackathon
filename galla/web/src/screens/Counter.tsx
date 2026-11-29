import { CartCard } from "../components/CartCard";
import { LiveStrip } from "../components/Voice";
import {
  ControlBar, PaymentPanel, ReplyBubble, SummaryCard, TestConsole, Transcript, Tray,
} from "../components/Panels";
import { useStore } from "../store";

export function Counter() {
  const { carts, closing, focusedId } = useStore();
  // Closing carts keep their place in the grid while the "paid" stamp shows.
  const cards = [
    ...carts.map((c) => ({ cart: c, closing: undefined })),
    ...Object.values(closing).map((c) => ({ cart: c.cart, closing: c })),
  ].sort((a, b) => a.cart.opened_at - b.cart.opened_at);
  const empty = cards.length === 0;
  return (
    <div className="counter">
      <ControlBar />
      <LiveStrip />
      <div className="counter-grid">
        <div className="main-col">
          <Transcript />
          <section className="carts">
            {cards.map(({ cart, closing: cl }) => (
              <CartCard key={cart.id} cart={cart} closing={cl}
                focused={!cl && cart.id === focusedId} />
            ))}
            {empty && (
              <div className="carts-empty">
                <p>No open carts.</p>
                <p className="hint">Each customer who orders gets their own colour-coded cart.</p>
              </div>
            )}
          </section>
          <TestConsole />
        </div>
        <aside className="side-col">
          <ReplyBubble />
          <Tray />
          <PaymentPanel />
          <SummaryCard />
        </aside>
      </div>
    </div>
  );
}
