import os
import io
import json
import time

from flask import Flask, render_template, request, jsonify, send_file
from flask_socketio import SocketIO

from core.session import ExamSession
from core.report  import generate_pdf_report

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "examguard-secret-key")
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="eventlet")

# active session — only one at a time for now
current_session = None

os.makedirs("reports", exist_ok=True)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")


@app.route("/api/start", methods=["POST"])
def start_session():
    global current_session
    data         = request.json or {}
    student_name = data.get("student_name", "Unknown Student")
    exam_name    = data.get("exam_name",    "Online Exam")

    current_session = ExamSession(student_name, exam_name)
    return jsonify({
        "status":       "started",
        "session_id":   current_session.session_id,
        "student_name": student_name,
        "exam_name":    exam_name,
    })


@app.route("/api/stop", methods=["POST"])
def stop_session():
    global current_session
    if not current_session:
        return jsonify({"status": "no session"})

    summary = current_session.get_summary()

    # save session json so we can pull it later for the pdf
    path = f"reports/session_{current_session.session_id}.json"
    with open(path, "w") as f:
        f.write(current_session.to_json())

    return jsonify({"status": "stopped", "summary": summary, "session_id": current_session.session_id})


# browser sends detection results here every frame via this endpoint
# all the mediapipe heavy lifting happens in the browser, not on server
@socketio.on("detection_result")
def handle_detection(data):
    global current_session
    if not current_session:
        return

    alerts     = data.get("alerts",     [])
    risk_score = data.get("risk_score", 0)

    current_session.log_risk(risk_score)
    for alert in alerts:
        current_session.log_event(alert)

    # send back the enriched state so dashboard can update
    socketio.emit("state_update", {
        "risk_score":  risk_score,
        "alerts":      alerts,
        "event_count": len(current_session.events),
        "events":      current_session.events[-5:],   # last 5 for the live feed
    })


@app.route("/api/report/<session_id>/pdf")
def download_pdf(session_id):
    # if session still in memory, use it directly
    if current_session and current_session.session_id == session_id:
        pdf = generate_pdf_report(current_session)
        return send_file(
            io.BytesIO(pdf),
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"ExamGuard_{session_id}.pdf"
        )

    # otherwise try loading from saved json
    path = f"reports/session_{session_id}.json"
    if os.path.exists(path):
        with open(path) as f:
            saved = json.load(f)
        # reconstruct a minimal session object just for the report
        sess = ExamSession(
            saved["summary"]["student_name"],
            saved["summary"]["exam_name"]
        )
        sess.events       = saved.get("events", [])
        sess.risk_history = saved.get("risk_history", [])
        sess.alert_counts.update(saved["summary"].get("alert_counts", {}))
        pdf = generate_pdf_report(sess)
        return send_file(
            io.BytesIO(pdf),
            mimetype="application/pdf",
            as_attachment=True,
            download_name=f"ExamGuard_{session_id}.pdf"
        )

    return jsonify({"error": "session not found"}), 404


@app.route("/api/status")
def status():
    if current_session:
        return jsonify(current_session.get_summary())
    return jsonify({"status": "idle"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    print(f"ExamGuard AI running at http://localhost:{port}")
    socketio.run(app, host="0.0.0.0", port=port, debug=False)
