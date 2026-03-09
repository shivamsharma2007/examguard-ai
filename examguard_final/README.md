# ExamGuard AI

Real-time AI-powered exam proctoring built with MediaPipe, Flask, and WebSockets. Detects cheating behaviors live in the browser — no server-side camera access required, which means it works on any cloud deployment out of the box.

---

## What it detects

| Signal | Method | Severity |
|---|---|---|
| Gaze deviation | Iris landmark tracking via Face Mesh | High |
| Lip movement | Adaptive lip-ratio baseline calibration | Medium |
| Multiple faces | Separate Face Detection model | Critical |
| Phone / object | Hand position tracking | Medium |
| Student absent | Face presence check per frame | High |

All detection runs **inside the browser** using MediaPipe's JavaScript SDK. The server only receives detection results — it never touches the camera feed. This is what makes deployment on Render, Railway, or any HTTPS host work without any special configuration.

---

## Project structure

```
examguard/
├── app.py              — Flask server and SocketIO event handlers
├── core/
│   ├── session.py      — Tracks events, risk history, and verdicts
│   ├── report.py       — Generates PDF reports with ReportLab
│   └── __init__.py
├── templates/
│   ├── index.html      — Landing page
│   └── dashboard.html  — Live proctoring dashboard (MediaPipe JS runs here)
├── requirements.txt
├── Procfile            — For Render / Railway deployment
├── render.yaml         — One-click Render.com deploy config
└── railway.json        — Railway.app deploy config
```

---

## Running locally

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Start the server
python app.py

# 3. Open in browser
# http://localhost:5000
```

Allow camera access when the browser asks. That's it.

---

## Deploying to Render.com (free tier)

1. Push the project to a GitHub repository.

2. Go to [render.com](https://render.com) and sign in with GitHub.

3. Click **New +** → **Web Service** and connect your repository.

4. Render will auto-detect `render.yaml` and fill in the settings. If it doesn't, set these manually:
   - **Build command:** `pip install -r requirements.txt`
   - **Start command:** `gunicorn -k eventlet -w 1 --bind 0.0.0.0:$PORT app:app`

5. Click **Create Web Service**. Deployment takes 3–5 minutes.

6. Your live URL will look like `https://examguard-ai.onrender.com`.

Camera access works automatically because Render provides HTTPS, and modern browsers only allow `getUserMedia()` on secure origins.

---

## Deploying to Railway.app

```bash
npm install -g @railway/cli
railway login
railway init
railway up
```

Done. Railway reads `railway.json` and handles the rest.

---

## How the architecture works

The heavy lifting — Face Mesh, Hand Tracking, Face Detection — all runs in the user's browser via MediaPipe's WASM-based JavaScript library. Each processed frame produces a list of alerts and a risk score, which get sent to the Flask server over a WebSocket. The server records these events in the session object and broadcasts the enriched state back to the dashboard.

This design has two big advantages. First, it works on any hosting platform because the server doesn't need a GPU, OpenCV, or camera access. Second, no video data ever leaves the user's machine, which makes the system genuinely privacy-respecting.

---

## Generating PDF reports

After stopping a session, a PDF report is automatically available via the dashboard. It includes a verdict (Clean / Suspicious / High Risk), a full event log with timestamps, an alert breakdown by type, and session metadata. Reports are also saved as JSON in the `/reports` directory so they can be regenerated later.

---

## Configuration

There's nothing required. Optional environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `SECRET_KEY` | `examguard-secret-key` | Flask session signing |
| `PORT` | `5000` | Server port |

On Render, `SECRET_KEY` is auto-generated from `render.yaml`.

---

## Detection accuracy notes

Gaze tracking uses MediaPipe's iris landmark refinement, which gives sub-pixel iris position estimates. The gaze detection threshold (0.35 normalized units) was tuned to minimize false positives for natural head movement while still catching deliberate off-screen glances.

Lip movement uses a per-session adaptive baseline calibrated over the first 40 frames. This accounts for natural differences between students so someone with a slightly open resting mouth doesn't trigger constant false alerts.

---

Built with MediaPipe · Flask-SocketIO · ReportLab · Chart.js
