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
    <td valign="top" width="25%"><img src="docs/screenshots/01-first-launch.png" width="100%" alt="First launch"></td>
    <td valign="top" width="25%"><img src="docs/screenshots/02-three-customers.png" width="100%" alt="Counter"></td>
    <td valign="top" width="25%"><img src="docs/screenshots/03-upi-closes-a-bill.png" width="100%" alt="UPI closes a bill"></td>
    <td valign="top" width="25%"><img src="docs/screenshots/04-upi-fits-two-bills.png" width="100%" alt="UPI fits two bills"></td>
  </tr>
  <tr>
    <td valign="top" align="center"><sub>Two taps to start listening</sub></td>
    <td valign="top" align="center"><sub>One bill per customer, named by its items</sub></td>
    <td valign="top" align="center"><sub>UPI payment closes the matching bill</sub></td>
    <td valign="top" align="center"><sub>Fits two bills? Galla asks, never guesses</sub></td>
  </tr>
  <tr>
    <td valign="top"><img src="docs/screenshots/07-fix-a-line.png" width="100%" alt="Fix a line"></td>
    <td valign="top"><img src="docs/screenshots/09-close-the-day.png" width="100%" alt="Today"></td>
    <td valign="top"><img src="docs/screenshots/10-khata.png" width="100%" alt="Khata"></td>
    <td valign="top"><img src="docs/screenshots/14-model-key-not-set.png" width="100%" alt="Key not set"></td>
  </tr>
  <tr>
    <td valign="top" align="center"><sub>Long-press a line to change or move it</sub></td>
    <td valign="top" align="center"><sub>Today: UPI, cash and khata totals</sub></td>
    <td valign="top" align="center"><sub>Khata: who owes what</sub></td>
    <td valign="top" align="center"><sub>No keys? Speech says "key not set"</sub></td>
  </tr>
</table>
