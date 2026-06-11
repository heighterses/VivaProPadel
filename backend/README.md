# VivaProPadel — Flask backend

A small, runnable Flask API for court booking + payments. It serves the
`VivaProPadel.dc.html` frontend and exposes a JSON API the booking panel
posts to on **Confirm & Pay**.

## Run it

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open **http://localhost:5000** — the site is served by Flask and the
booking flow will POST to the API. (The static preview also works on its
own; the frontend's `fetch` to `/api/bookings` fails silently when there's
no server, so the demo confirmation still shows.)

## API

| Method | Path | Purpose |
|---|---|---|
| `GET`  | `/api/courts` | List the 5 courts (id, name, surface, color, premium) |
| `GET`  | `/api/availability?court=c3&date=2026-06-11` | Per-hour `available` / `booked` map |
| `POST` | `/api/quote` | Server-side price for a slot (peak/off-peak + premium) |
| `POST` | `/api/bookings` | Re-checks availability, charges payment, creates booking |
| `GET`  | `/api/bookings/<reference>` | Look up a confirmed booking |

### Example: create a booking

```bash
curl -X POST http://localhost:5000/api/bookings \
  -H "Content-Type: application/json" \
  -d '{
    "court_id": "c3", "date_index": 0, "start_hour": 18,
    "duration": 1.5, "method": "card",
    "card": {"name":"Alex Rivera","number":"4242424242424242","exp":"12 / 28","cvv":"123"}
  }'
```

## Files

- `app.py` — Flask app, routes, serves the frontend
- `models.py` — SQLAlchemy `Court` + `Booking` models, seed data
- `payments.py` — pricing logic + a **payment stub** (swap `charge()` for Stripe/Adyen/Redsys)

## Notes

- Prices are computed **server-side** in `payments.quote()` so the client
  total can't be tampered with.
- The DB is SQLite (`vivapropadel.db`), created and seeded on first run.
- `charge()` is a stub — it validates a fake card and always succeeds.
  Replace its body with your real payment provider's SDK call.
