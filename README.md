# Strongman Machine — Payments & Leaderboard

[![Python](https://img.shields.io/badge/Python-3-blue?logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-web%20app-black?logo=flask)](https://flask.palletsprojects.com/)
[![Database](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Mode](https://img.shields.io/badge/payments-mock%20%2F%20development-orange)](#project-status-and-limitations)

Backend and kiosk web application for the service side of a connected strength-testing machine. It guides a player through a QR-payment simulation, authorizes a short machine-unlock window after confirmation, stores attempts, and presents a live top-10 leaderboard with summary statistics.

This repository is one half of the wider Strongman Machine system. The companion [**strongman-machine** repository](https://github.com/klukvo4ka/strongman-machine) contains the machine-side / hardware-controller component for force measurement and score calculation.

> **Portfolio note:** the WeChat Pay and Alipay flows in this repository are intentionally mock/development implementations. No live payment API integration is claimed here.

## What it does

- Registers or reuses a player by nickname; phone number is optional.
- Creates a payment record for a configurable per-attempt price (currently `5.0`).
- Generates a QR image for a WeChat Pay-style or Alipay-style **mock** payment URL.
- Simulates payment success in development mode and records the payment as paid.
- Creates a single-use, 60-second permission to unlock the machine after confirmation.
- Sends a non-blocking unlock pulse through Raspberry Pi GPIO, or logs a simulated pulse in mock mode.
- Stores force, score, category, payment reference, timestamp, and machine identifier for each attempt.
- Computes each player's best score, individual rank, top 10, and aggregate statistics.
- Provides player, leaderboard, and admin dashboard pages plus JSON endpoints.

## Player flow

```text
Player enters nickname
        │
        ▼
Chooses WeChat Pay or Alipay
        │
        ▼
Application creates a payment record + mock QR code
        │
        ▼
Mock payment confirmation
        │
        ▼
60-second, single-use unlock permission
        │
        ▼
UnlockController sends GPIO pulse (or mock pulse)
        │
        ▼
Machine-side controller measures force and calculates score
        │
        ▼
Attempt result is submitted and saved
        │
        ▼
Leaderboard and statistics refresh
```

## Architecture

```text
┌──────────────────────────────────┐
│ Flask web app                     │
│ app.py + HTML kiosk/admin views   │
└───────────────┬──────────────────┘
                │
     ┌──────────┼───────────┐
     ▼          ▼           ▼
 payment.py  webhook.py  leaderboard.py
 mock QR     confirmation rankings + stats
     │          │           │
     └──────────┴─────┬─────┘
                      ▼
              storage.py / SQLite
                      │
                      ▼
               machine.py
        Raspberry Pi GPIO unlock pulse
```

## Payment flow

`payment.py` supports two provider-shaped mock flows:

| Provider selected by player | Mock QR payload created | Result |
| --- | --- | --- |
| `wechat` | `weixin://...mock_<payment-id>` | QR PNG returned as Base64 |
| `alipay` | `https://qr.alipay.com/mock_<payment-id>` | QR PNG returned as Base64 |

In `MOCK_MODE=True` (the repository default), the `/mock/pay/<payment_id>` endpoint marks a payment as paid. `webhook.py` then places that payment ID in an in-memory pending-unlock map for 60 seconds. The player page polls its status every two seconds, requests the unlock, and shows the **GO!** state when it succeeds.

Provider-specific notification handlers also exist for WeChat-shaped (`out_trade_no`, `result_code`) and Alipay-shaped (`out_trade_no`, `trade_status`) callback data. They update the same payment and unlock state.

## Machine unlocking

`UnlockController` keeps web requests responsive by sending the physical pulse in a daemon thread.

| Mode | Behaviour |
| --- | --- |
| Development / mock | Logs `UNLOCK PULSE SENT`; no hardware access is attempted. |
| Raspberry Pi | Uses `RPi.GPIO` in BCM mode and emits a configurable HIGH/LOW pulse. Defaults: GPIO 17, 0.5 seconds. |

The authorization is consumed on use, so the same completed payment cannot be used for a second unlock through the current in-memory state.

## Leaderboard and statistics

Each saved attempt contains a player ID, payment ID, force in kilograms, score, category, timestamp, and machine ID. The public leaderboard shows the best score per player, their highest recorded force, and total number of attempts.

The app exposes:

- top 10 ranked players;
- a player's current rank after saving a result;
- total attempts and distinct players;
- highest score, highest force, and average score;
- a personal-best flag when the submitted score equals the player's stored best score.

The public leaderboard refreshes data every 10 seconds; the admin page refreshes every 15 seconds.

## Routes and JSON API

| Route | Method | Purpose |
| --- | --- | --- |
| `/` | GET | Redirects to the public leaderboard. |
| `/play` | GET | Player payment kiosk. |
| `/play/start` | POST | Creates/reuses player, creates payment, returns a mock QR payload. |
| `/play/status/<payment_id>` | GET | Reports whether the payment has an active unlock permission. |
| `/play/unlock/<payment_id>` | POST | Consumes a pending permission and starts the unlock pulse. |
| `/play/result` | POST | Saves an attempt and returns rank plus personal-best status. |
| `/mock/pay/<payment_id>` | POST | Simulates payment confirmation when mock mode is enabled. |
| `/leaderboard` | GET | Public leaderboard page. |
| `/api/leaderboard` | GET | Top-10 leaderboard as JSON. |
| `/api/stats` | GET | Summary statistics as JSON. |
| `/admin` | GET | Dashboard for statistics and leaderboard monitoring. |

## Technology

- Python
- Flask
- SQLite with foreign-key enforcement
- `qrcode[pil]` for PNG QR generation
- Raspberry Pi `RPi.GPIO` support when hardware mode is enabled
- Vanilla HTML, CSS, and browser `fetch` for the kiosk and dashboards
- Gunicorn deployment command supplied through `Procfile`

## Project structure

```text
strongman-leaderboard/
├── app.py               # Flask routes and application bootstrap
├── config.py            # Runtime defaults: mode, database, price, GPIO, port
├── payment.py           # Mock WeChat/Alipay QR order creation
├── webhook.py           # Payment-confirmation and unlock-permission logic
├── machine.py           # Mock or Raspberry Pi GPIO unlock controller
├── storage.py           # SQLite initialization and data access
├── leaderboard.py       # Rankings and aggregate statistics
├── schema.sql           # Players, payments, and attempts tables
├── templates/
│   ├── pay.html         # Player payment and unlock experience
│   ├── leaderboard.html # Public leaderboard
│   └── admin.html       # Monitoring dashboard
├── requirements.txt
└── Procfile
```

## Relationship to `strongman-machine`

The two repositories divide responsibilities between the physical machine and the service layer:

| Component | Responsibility |
| --- | --- |
| [**strongman-machine**](https://github.com/klukvo4ka/strongman-machine) | Machine-side hardware controller: force measurement, score calculation, local strike handling, and machine-facing API. |
| **strongman-leaderboard** (this repository) | Player flow, payment simulation, unlock authorization, persistence, rankings, and web dashboards. |

The service accepts a completed result through `POST /play/result`; the machine/controller integration is therefore the natural handoff point between measurement and leaderboard persistence.

## Run locally

The following commands follow the repository's `requirements.txt`, `config.py`, and Flask entry point:

```bash
git clone https://github.com/klukvo4ka/strongman-leaderboard.git
cd strongman-leaderboard

python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open [http://localhost:5002](http://localhost:5002). With the default configuration, the SQLite database is initialized at `/tmp/leaderboard.db`, `MOCK_MODE` is enabled, and the price shown by the player page is 5 yuan per attempt.

For process-based deployment, the included `Procfile` runs:

```text
gunicorn app:app --bind 0.0.0.0:$PORT
```

## Project status and limitations

This is a functional prototype of the payment, unlocking, and leaderboard layer. Its boundaries are explicit:

- **WeChat Pay and Alipay are not connected to live provider APIs.** When `MOCK_MODE=False`, `payment.py` raises `NotImplementedError` for order creation because production integration is not configured.
- The QR codes represent mock payment URLs; the mock confirmation endpoint is for development only.
- Although provider-shaped notification handlers exist in `webhook.py`, `app.py` does not currently expose public production webhook routes for them.
- Pending unlocks are kept in memory. They expire after 60 seconds and do not survive an application restart.
- The result endpoint receives score and force values from the request. A production deployment should validate or sign results at the machine/controller boundary and verify that the referenced payment was paid.
- The `/admin` page is a monitoring UI, not an authenticated administrative area; access control is outside the current prototype.
- GPIO mode requires deployment on compatible Raspberry Pi hardware with `RPi.GPIO` available and the pin wiring verified. The default mock mode is safe for local development.

## License

No license file is currently included in the repository.
