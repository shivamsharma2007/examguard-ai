import io
from datetime import datetime

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer,
        Table, TableStyle, HRFlowable
    )
    from reportlab.lib.enums import TA_CENTER
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False


ALERT_META = {
    "gaze_away":       ("👀", "Gaze Deviation",   "HIGH"),
    "lip_movement":    ("🗣️", "Lip Movement",     "MEDIUM"),
    "multiple_faces":  ("👥", "Multiple Faces",   "CRITICAL"),
    "phone_suspected": ("📱", "Phone / Object",   "MEDIUM"),
    "no_face":         ("🙈", "Student Absent",   "HIGH"),
}

VERDICT_COLORS = {
    "clean":      "#00cc66",
    "suspicious": "#ffaa00",
    "high_risk":  "#ff3333",
}


def generate_pdf_report(session) -> bytes:
    if not HAS_REPORTLAB:
        return b""

    summary = session.get_summary()
    buf     = io.BytesIO()
    doc     = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=20*mm, rightMargin=20*mm,
        topMargin=20*mm,  bottomMargin=20*mm
    )
    styles = getSampleStyleSheet()
    story  = []

    def h(text, size=14, bold=True, color="#0a0a0f", space=3):
        return Paragraph(text, ParagraphStyle(
            "x", parent=styles["Normal"],
            fontSize=size,
            fontName="Helvetica-Bold" if bold else "Helvetica",
            textColor=colors.HexColor(color),
            spaceAfter=space*mm
        ))

    story += [
        h("ExamGuard AI", 26, space=2),
        h("Automated Proctoring Report", 10, bold=False, color="#666688", space=6),
        HRFlowable(width="100%", thickness=2, color=colors.HexColor("#1a1a2e")),
        Spacer(1, 6*mm),
    ]

    # verdict banner
    vc = colors.HexColor(VERDICT_COLORS.get(summary["verdict"]["code"], "#888"))
    vt = Table([[h(f"VERDICT: {summary['verdict']['label']}", 18, color="#ffffff")]], colWidths=["100%"])
    vt.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,-1), vc),
        ("TOPPADDING",    (0,0), (-1,-1), 10),
        ("BOTTOMPADDING", (0,0), (-1,-1), 10),
    ]))
    story += [vt, Spacer(1, 6*mm)]

    # session info
    info = [
        ["Student",      summary["student_name"],  "Exam",         summary["exam_name"]],
        ["Session ID",   summary["session_id"],    "Date",         summary["start_time"]],
        ["Duration",     f"{summary['duration_sec']}s",  "Avg Risk", f"{summary['avg_risk_score']}/100"],
        ["Flagged Time", f"{summary['flagged_pct']}%",   "Events",   str(summary["total_events"])],
    ]
    it = Table(info, colWidths=[35*mm, 55*mm, 35*mm, 45*mm])
    it.setStyle(TableStyle([
        ("FONTNAME",      (0,0), (0,-1), "Helvetica-Bold"),
        ("FONTNAME",      (2,0), (2,-1), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), 9),
        ("ROWBACKGROUNDS",(0,0), (-1,-1), [colors.HexColor("#f0f0f8"), colors.HexColor("#f8f8fc")]),
        ("GRID",          (0,0), (-1,-1), 0.5, colors.HexColor("#ddddee")),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("LEFTPADDING",   (0,0), (-1,-1), 6),
    ]))
    story += [it, Spacer(1, 8*mm)]

    # alert breakdown
    story.append(h("Alert Summary"))
    if summary["alert_counts"]:
        rows = [["#", "Alert Type", "Count", "Severity"]]
        for i, (atype, count) in enumerate(summary["alert_counts"].items(), 1):
            icon, label, sev = ALERT_META.get(atype, ("⚠", atype, "MEDIUM"))
            rows.append([str(i), f"{icon} {label}", str(count), sev])
        at = Table(rows, colWidths=[15*mm, 85*mm, 25*mm, 35*mm])
        at.setStyle(TableStyle([
            ("BACKGROUND",    (0,0), (-1,0), colors.HexColor("#1a1a2e")),
            ("TEXTCOLOR",     (0,0), (-1,0), colors.white),
            ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
            ("FONTSIZE",      (0,0), (-1,-1), 9),
            ("ROWBACKGROUNDS",(0,1), (-1,-1), [colors.HexColor("#f5f5fb"), colors.white]),
            ("GRID",          (0,0), (-1,-1), 0.5, colors.HexColor("#ddddee")),
            ("TOPPADDING",    (0,0), (-1,-1), 5),
            ("BOTTOMPADDING", (0,0), (-1,-1), 5),
            ("LEFTPADDING",   (0,0), (-1,-1), 6),
        ]))
        story.append(at)
    else:
        story.append(Paragraph("No alerts recorded.", styles["Normal"]))

    story.append(Spacer(1, 8*mm))

    # event log
    if session.events:
        story.append(h("Detailed Event Log"))
        rows = [["#", "Time", "Event", "Severity"]]
        for ev in session.events[-50:]:
            rows.append([str(ev["id"]), f"{ev['elapsed']}s", f"{ev['icon']} {ev['label']}", ev["severity"].upper()])
        et = Table(rows, colWidths=[12*mm, 20*mm, 110*mm, 25*mm])
        et.setStyle(TableStyle([
            ("BACKGROUND",    (0,0), (-1,0), colors.HexColor("#1a1a2e")),
            ("TEXTCOLOR",     (0,0), (-1,0), colors.white),
            ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
            ("FONTSIZE",      (0,0), (-1,-1), 8),
            ("ROWBACKGROUNDS",(0,1), (-1,-1), [colors.HexColor("#f5f5fb"), colors.white]),
            ("GRID",          (0,0), (-1,-1), 0.5, colors.HexColor("#ddddee")),
            ("TOPPADDING",    (0,0), (-1,-1), 4),
            ("BOTTOMPADDING", (0,0), (-1,-1), 4),
            ("LEFTPADDING",   (0,0), (-1,-1), 5),
        ]))
        story.append(et)

    story += [
        Spacer(1, 10*mm),
        HRFlowable(width="100%", thickness=1, color=colors.HexColor("#ddddee")),
        Paragraph(
            f"Generated by ExamGuard AI  •  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            ParagraphStyle("footer", fontSize=8, textColor=colors.grey, alignment=TA_CENTER, spaceBefore=3*mm)
        )
    ]

    doc.build(story)
    return buf.getvalue()
