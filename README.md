# Galla: voice billing for the kirana counter

Galla is a phone kept on a kirana counter. It listens to the conversation (Hindi, Hinglish or English), turns it into bills, closes them when the UPI payment lands, and keeps the khata.

## Run it

```bash
docker compose up --build      # then open http://localhost:3000
```

No keys or `.env` are needed to start it. Without keys the app runs and shows "key not set" where a feature needs one (live mic, spoken replies, the agent model). To turn them on, copy `.env.example` to `.env`, fill in what you have, and run the command again.

The app is in [`galla-next/`](galla-next/) (Next.js); see its README for how it works. `galla/` is the earlier FastAPI proof of concept.

## The app

On a laptop, http://localhost:3000 shows the phone app with 22 demo flows beside it: pick one and tap through it. On a phone, the app fills the screen.

<table>
  <tr>
    <td align="center" width="25%"><img src="docs/screenshots/01-first-launch.png" width="180" alt="First launch"><br><sub>Two taps to start listening</sub></td>
    <td align="center" width="25%"><img src="docs/screenshots/02-three-customers.png" width="180" alt="Counter"><br><sub>Each customer's order becomes its own bill, named by its items</sub></td>
    <td align="center" width="25%"><img src="docs/screenshots/03-upi-closes-a-bill.png" width="180" alt="UPI closes a bill"><br><sub>A matching UPI payment closes the bill, and Galla says so aloud</sub></td>
    <td align="center" width="25%"><img src="docs/screenshots/04-upi-fits-two-bills.png" width="180" alt="UPI fits two bills"><br><sub>If a payment fits two bills, Galla asks instead of guessing</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/07-fix-a-line.png" width="180" alt="Fix a line"><br><sub>Long-press any line to change, move or remove it</sub></td>
    <td align="center"><img src="docs/screenshots/09-close-the-day.png" width="180" alt="Today"><br><sub>Today: the total, split into UPI, cash and khata</sub></td>
    <td align="center"><img src="docs/screenshots/10-khata.png" width="180" alt="Khata"><br><sub>Khata: who owes what</sub></td>
    <td align="center"><img src="docs/screenshots/14-model-key-not-set.png" width="180" alt="Key not set"><br><sub>Without keys, everything else works and speech says "key not set"</sub></td>
  </tr>
</table>
