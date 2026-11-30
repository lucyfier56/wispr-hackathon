# Galla: voice billing for the kirana counter

Galla is a phone kept on a kirana counter. It listens to the conversation (Hindi, Hinglish or English), turns it into bills, closes them when the UPI payment lands, and keeps the khata.

## Run it

```bash
docker compose up --build      # then open http://localhost:3000
```

No keys or `.env` are needed to start it. Without keys the app runs and shows "key not set" where a feature needs one (live mic, spoken replies, the agent model). To turn them on, copy `.env.example` to `.env`, fill in what you have, and run the command again.

The app is in [`galla-next/`](galla-next/) (Next.js); see its README for how it works. `galla/` is the earlier FastAPI proof of concept.

## The main page

Open http://localhost:3000 on a laptop and Galla runs inside a phone frame. The 22 flows are on the left: pick one to set the scene, then tap its steps to play what the customer or shopkeeper says. The demo tools on the right let you say a line as any speaker, send a UPI payment, or change the phone's conditions (mic blocked, offline, no speech key).

![The main page: the 22 flows on the left, the phone app in the middle, the demo tools on the right](docs/screenshots/laptop.png)

## The phone app

Every sale spoken at the counter becomes a correct bill, without the shopkeeper touching the phone. On a phone the app fills the screen. It has three tabs, **Counter** (the open bills), **Today** (the day's money) and **Khata** (who owes what), with Settings behind the gear.

<table>
  <tr>
    <td align="center"><img src="docs/screenshots/01-first-launch.png" width="190" alt="First launch"><br><sub>First launch: two taps to start</sub></td>
    <td align="center"><img src="docs/screenshots/02-three-customers.png" width="190" alt="Counter with three bills"><br><sub>Counter: one bill per customer</sub></td>
    <td align="center"><img src="docs/screenshots/10-khata.png" width="190" alt="Khata"><br><sub>Khata: who owes what</sub></td>
    <td align="center"><img src="docs/screenshots/15-settings.png" width="190" alt="Settings"><br><sub>Settings: replies, items, keys</sub></td>
  </tr>
</table>

### How the shopkeeper tells customers apart

The same way they do today: by what each person asked for, how they spoke, and who came first. A bill is titled by its first items ("Milk, Maggi"), with the customer's first words and language above it, in arrival order. Once a name is said ("Ravi bhaiya ke khaate mein likh do"), the name takes over.

- **Questions name items, not colours.** "Bread kiska hai? Maggi wale, cheeni wale, ya naya?" The answer is how a shopkeeper already talks: "Maggi wale ka".
- **Most questions are never asked.** An item nobody claims waits quietly. Galla asks aloud only after 20 seconds.

### Every flow, and what happens when it goes wrong

| Stage | Flow | What Galla does |
|---|---|---|
| Selling | One customer, paid by UPI | Opens a bill titled by the items and ticks the lines the shopkeeper repeats back. It closes the bill quietly when the matching UPI arrives, with a soft sound and a spoken reply. Undo stays on the row |
| | Three customers at once | One bill per customer, told apart by what they asked for, how they spoke and when |
| | Change or remove an item | Corrections show what changed |
| | Galla isn't sure of an item | Unsure and unknown items are never billed silently |
| | Nobody claimed an item | The item waits. After 20 seconds Galla asks, aloud and on screen, naming the bills by their items |
| | TV and chit-chat | Talk that isn't an order changes nothing |
| Getting paid | Paid in cash, with change | Galla does the change sum: "₹23 wapas dijiye" |
| | Put it on khata | Credit is written the moment it's said, and a new name opens a new khata |
| | UPI fits two bills | Never guesses: two bills total ₹42, so Galla asks which one |
| | UPI matches no bill | Says it once, then leaves a quiet amber row. Tap it and the likely answer comes first: a khata customer who owes enough to have paid it back |
| Fixing mistakes | Undo a wrong close | Every close can be undone, so nothing asks "are you sure?". The bill comes back exactly as it was |
| | Fix a line by hand | Long-press any line (right-click on a laptop) to change its quantity, move it to another bill or remove it |
| | Customer walked away | Old bills fade, and clear in one line |
| Khata and questions | Ask Galla | Answers aloud and on screen, then gets out of the way |
| | Khata repayment | Money back on khata is one spoken line. Khata lists customers by what they owe, with every entry |
| Closing | Close the day | The day's total with its UPI, cash and khata split, the cash that should be in the drawer, and anything left to check |
| When it breaks | Microphone blocked | Says why it can't hear and the one fix, on screen only: speaking an error at a customer would embarrass the shopkeeper |
| | No internet | Bills are safe. When it's back, Galla says exactly how long it missed and what to check |
| | No speech key | Says live listening isn't set up and offers a sample rush. Everything that doesn't need the key keeps working; the details are in Settings |

<table>
  <tr>
    <td align="center"><img src="docs/screenshots/03-upi-closes-a-bill.png" width="190" alt="UPI closes a bill"><br><sub>₹98 on UPI closes "Milk, Maggi"</sub></td>
    <td align="center"><img src="docs/screenshots/04-upi-fits-two-bills.png" width="190" alt="UPI fits two bills"><br><sub>₹42 fits two bills: Galla asks</sub></td>
    <td align="center"><img src="docs/screenshots/05-upi-matches-no-bill.png" width="190" alt="UPI matches no bill"><br><sub>₹500 matches no bill: it waits</sub></td>
    <td align="center"><img src="docs/screenshots/06-what-was-this-payment.png" width="190" alt="What was this payment"><br><sub>The likely answer comes first</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/07-fix-a-line.png" width="190" alt="Fix a line by hand"><br><sub>Long-press a line to fix it</sub></td>
    <td align="center"><img src="docs/screenshots/08-customer-walked-away.png" width="190" alt="Customer walked away"><br><sub>An old bill fades</sub></td>
    <td align="center"><img src="docs/screenshots/09-close-the-day.png" width="190" alt="Close the day"><br><sub>Close the day</sub></td>
    <td align="center"><img src="docs/screenshots/11-mic-blocked.png" width="190" alt="Microphone blocked"><br><sub>Microphone blocked</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="docs/screenshots/12-back-online.png" width="190" alt="Back online"><br><sub>Back online: missed 40 seconds</sub></td>
    <td align="center"><img src="docs/screenshots/13-no-speech-key.png" width="190" alt="No speech key"><br><sub>No speech key set</sub></td>
    <td align="center"><img src="docs/screenshots/14-model-key-not-set.png" width="190" alt="Model key not set"><br><sub>A line said with no model key</sub></td>
    <td></td>
  </tr>
</table>

### Everything Galla says aloud

Replies are in Hindi by default, or English (Settings → Replies in). Bills are named by their items in replies too.

| When | Hindi | English |
|---|---|---|
| UPI closes a bill | Doodh, Maggi ka ₹98 aa gaya | Milk, Maggi bill, ₹98 received |
| Cash with change | ₹23 wapas dijiye | Give back ₹23 |
| Put on khata | Ravi bhaiya ke khaate mein ₹42.50. Kul ₹642.50 | ₹42.50 on Ravi bhaiya's khata. Now ₹642.50 |
| New khata | Sunita didi, naya khaata, ₹77 | New khata for Sunita didi, ₹77 |
| Loose item | Bread kiska hai? Maggi wale, cheeni wale, ya naya? | Whose bread? Maggi, sugar, or someone new? |
| UPI fits two bills | ₹42 aaye. Maggi wala ya Ande wala? | ₹42 received. Maggi bill or Eggs bill? |
| UPI fits none | ₹500 aaye, koi bill nahi | ₹500 received, no bill matches |
| Today's total | Aaj ₹4,860, 38 bill | Today ₹4,860 in 38 bills |
| Someone's balance | Ravi bhaiya ke ₹600 baaki | Ravi bhaiya owes ₹600 |
| Khata repayment | Ravi bhaiya ne ₹500 diye. Abhi ₹100 baaki | Ravi bhaiya paid ₹500. Now owes ₹100 |

When Galla can't hear, it stays silent and the header turns amber.
