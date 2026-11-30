# Galla: voice billing for the kirana counter

Galla is a phone kept on a kirana counter. It listens to the conversation (Hindi, Hinglish or English), turns it into bills, closes them when the UPI payment lands, and keeps the khata.

## Run it

```bash
docker compose up --build      # then open http://localhost:3000
```

No keys or `.env` are needed to start it. Without keys the app runs and shows "key not set" where a feature needs one (live mic, spoken replies, the agent model). To turn them on, copy `.env.example` to `.env`, fill in what you have, and run the command again.

The app is in [`galla-next/`](galla-next/) (Next.js); see its README for how it works. `galla/` is the earlier FastAPI proof of concept.
