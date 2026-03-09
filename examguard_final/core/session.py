import time
import json
from collections import defaultdict
from datetime import datetime


class ExamSession:
    def __init__(self, student_name="Student", exam_name="Exam"):
        self.student_name = student_name
        self.exam_name    = exam_name
        self.session_id   = str(int(time.time()))
        self.start_time   = time.time()

        self.events       = []
        self.risk_history = []
        self.alert_counts = defaultdict(int)
        self.total_frames   = 0
        self.flagged_frames = 0

        # track last time each alert fired so we don't spam
        self._last_fired = {}

    def log_event(self, alert):
        atype    = alert["type"]
        now      = time.time()
        cooldown = {"critical": 2.0, "high": 3.0, "medium": 5.0}.get(alert["severity"], 3.0)

        if now - self._last_fired.get(atype, 0) < cooldown:
            return   # too soon, skip
        self._last_fired[atype] = now

        self.events.append({
            "id":        len(self.events) + 1,
            "type":      atype,
            "label":     alert["label"],
            "severity":  alert["severity"],
            "icon":      alert["icon"],
            "elapsed":   round(now - self.start_time, 1),
            "timestamp": now,
        })
        self.alert_counts[atype] += 1

    def log_risk(self, score):
        self.risk_history.append({
            "t":     round(time.time() - self.start_time, 1),
            "score": score
        })
        self.total_frames += 1
        if score > 20:
            self.flagged_frames += 1

    def get_summary(self):
        duration = time.time() - self.start_time
        avg_risk = (
            sum(r["score"] for r in self.risk_history) / len(self.risk_history)
            if self.risk_history else 0
        )
        return {
            "student_name":   self.student_name,
            "exam_name":      self.exam_name,
            "session_id":     self.session_id,
            "start_time":     datetime.fromtimestamp(self.start_time).strftime("%Y-%m-%d %H:%M:%S"),
            "duration_sec":   round(duration, 1),
            "total_events":   len(self.events),
            "alert_counts":   dict(self.alert_counts),
            "avg_risk_score": round(avg_risk, 1),
            "flagged_pct":    round(100 * self.flagged_frames / max(1, self.total_frames), 1),
            "verdict":        self._verdict(avg_risk, len(self.events)),
        }

    def _verdict(self, avg_risk, total_events):
        if avg_risk < 10 and total_events < 3:
            return {"label": "CLEAN",      "color": "#00ff88", "code": "clean"}
        elif avg_risk < 30 and total_events < 10:
            return {"label": "SUSPICIOUS", "color": "#ffcc00", "code": "suspicious"}
        else:
            return {"label": "HIGH RISK",  "color": "#ff4444", "code": "high_risk"}

    def to_json(self):
        return json.dumps({
            "summary":      self.get_summary(),
            "events":       self.events,
            "risk_history": self.risk_history[-200:],
        }, default=str)
