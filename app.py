import os
import json
import sqlite3
import uuid
from datetime import datetime
from functools import wraps
from io import BytesIO

from flask import Flask, render_template, request, redirect, url_for, session, flash, send_file, abort
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")
DATABASE = os.environ.get("DATABASE_PATH", "temperament_results.db")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")

TEMPERAMENTS = ["Choleric", "Sanguine", "Melancholic", "Phlegmatic"]

QUESTIONS = [
    {"question": "When faced with a difficult situation, I usually:", "options": {"Choleric": "Take charge and make quick decisions", "Sanguine": "Stay positive and look for support from others", "Melancholic": "Analyze the situation carefully before acting", "Phlegmatic": "Remain calm and try to avoid unnecessary conflict"}},
    {"question": "People who know me would describe me as:", "options": {"Choleric": "Ambitious, direct, and determined", "Sanguine": "Friendly, lively, and outgoing", "Melancholic": "Thoughtful, careful, and detail-oriented", "Phlegmatic": "Peaceful, reliable, and patient"}},
    {"question": "In a team, I naturally prefer to:", "options": {"Choleric": "Lead the team and drive results", "Sanguine": "Motivate people and keep the atmosphere lively", "Melancholic": "Ensure quality, accuracy, and proper planning", "Phlegmatic": "Support others and maintain harmony"}},
    {"question": "My biggest strength is:", "options": {"Choleric": "Leadership and decisiveness", "Sanguine": "Communication and enthusiasm", "Melancholic": "Analysis and perfectionism", "Phlegmatic": "Patience and stability"}},
    {"question": "My biggest weakness may be:", "options": {"Choleric": "Impatience or being too controlling", "Sanguine": "Lack of focus or being too impulsive", "Melancholic": "Overthinking or being too critical", "Phlegmatic": "Avoiding confrontation or being too passive"}},
    {"question": "In my career, I am most attracted to:", "options": {"Choleric": "Leadership, management, entrepreneurship, or high-pressure roles", "Sanguine": "Creative, social, entertainment, sales, or hospitality roles", "Melancholic": "Research, auditing, analysis, healthcare, cybersecurity, compliance, or academic roles", "Phlegmatic": "Teaching, counseling, support, HR, or community service roles"}},
    {"question": "In relationships, I usually value:", "options": {"Choleric": "Passion, loyalty, and strong commitment", "Sanguine": "Fun, excitement, and emotional expression", "Melancholic": "Depth, loyalty, and emotional honesty", "Phlegmatic": "Peace, stability, and mutual understanding"}},
    {"question": "When under stress, I tend to:", "options": {"Choleric": "Become forceful, impatient, or demanding", "Sanguine": "Seek distraction, people, or encouragement", "Melancholic": "Withdraw, worry, or overanalyze", "Phlegmatic": "Become quiet, avoid pressure, or delay action"}},
    {"question": "I feel most fulfilled when:", "options": {"Choleric": "I achieve important goals and influence outcomes", "Sanguine": "I connect with people and enjoy life", "Melancholic": "I produce meaningful, accurate, and high-quality work", "Phlegmatic": "I live peacefully and help others feel supported"}},
    {"question": "My decision-making style is usually:", "options": {"Choleric": "Fast, firm, and goal-driven", "Sanguine": "Optimistic, emotional, and people-oriented", "Melancholic": "Careful, logical, and evidence-based", "Phlegmatic": "Slow, calm, and conflict-conscious"}},
    {"question": "When there is conflict, I usually:", "options": {"Choleric": "Confront the issue directly", "Sanguine": "Try to lighten the mood and keep communication open", "Melancholic": "Think deeply about what went wrong", "Phlegmatic": "Try to calm everyone down and restore peace"}},
    {"question": "My work style is best described as:", "options": {"Choleric": "Result-driven and assertive", "Sanguine": "Energetic and collaborative", "Melancholic": "Structured and detail-focused", "Phlegmatic": "Consistent and supportive"}},
    {"question": "When starting a new project, I first focus on:", "options": {"Choleric": "The goal, deadline, and expected result", "Sanguine": "The people involved and the excitement of the idea", "Melancholic": "The details, risks, and quality standards", "Phlegmatic": "The process, cooperation, and keeping things manageable"}},
    {"question": "My communication style is often:", "options": {"Choleric": "Direct and confident", "Sanguine": "Expressive and animated", "Melancholic": "Careful and precise", "Phlegmatic": "Gentle and diplomatic"}},
    {"question": "I am most uncomfortable when:", "options": {"Choleric": "Things move too slowly or lack direction", "Sanguine": "The environment feels boring or isolated", "Melancholic": "Standards are low or details are ignored", "Phlegmatic": "There is tension, pressure, or conflict"}},
    {"question": "When solving problems, I prefer to:", "options": {"Choleric": "Act quickly and fix the issue", "Sanguine": "Discuss it with others and find a positive way forward", "Melancholic": "Investigate root causes and verify the facts", "Phlegmatic": "Take a calm approach and avoid making things worse"}},
    {"question": "In meetings, I am likely to:", "options": {"Choleric": "Push for decisions and action points", "Sanguine": "Engage actively and energize the discussion", "Melancholic": "Ask detailed questions and examine evidence", "Phlegmatic": "Listen carefully and help build agreement"}},
    {"question": "My preferred environment is:", "options": {"Choleric": "Challenging, competitive, and goal-oriented", "Sanguine": "Social, flexible, and lively", "Melancholic": "Organized, quiet, and intellectually serious", "Phlegmatic": "Stable, peaceful, and cooperative"}},
    {"question": "When I receive criticism, I tend to:", "options": {"Choleric": "Defend my position or quickly improve", "Sanguine": "Feel discouraged but recover with encouragement", "Melancholic": "Reflect deeply and possibly take it personally", "Phlegmatic": "Stay quiet and avoid confrontation"}},
    {"question": "When leading others, I focus most on:", "options": {"Choleric": "Performance and results", "Sanguine": "Morale and motivation", "Melancholic": "Quality and correctness", "Phlegmatic": "Team harmony and support"}},
    {"question": "My planning style is:", "options": {"Choleric": "Strategic and outcome-focused", "Sanguine": "Flexible and idea-driven", "Melancholic": "Detailed and carefully structured", "Phlegmatic": "Practical and steady"}},
    {"question": "When making commitments, I usually:", "options": {"Choleric": "Commit strongly if it helps me achieve a goal", "Sanguine": "Commit enthusiastically when I feel excited", "Melancholic": "Commit carefully after assessing expectations", "Phlegmatic": "Commit when I feel comfortable and secure"}},
    {"question": "People may sometimes misunderstand me as:", "options": {"Choleric": "Too forceful or impatient", "Sanguine": "Too talkative or distracted", "Melancholic": "Too serious or critical", "Phlegmatic": "Too quiet or indecisive"}},
    {"question": "My motivation is strongest when:", "options": {"Choleric": "There is a target to win or achieve", "Sanguine": "There is recognition, fun, or social energy", "Melancholic": "There is meaning, excellence, or mastery", "Phlegmatic": "There is peace, appreciation, and consistency"}},
    {"question": "In a crisis, I am likely to:", "options": {"Choleric": "Take command and direct people", "Sanguine": "Encourage people and keep hope alive", "Melancholic": "Assess facts and identify what could go wrong", "Phlegmatic": "Stay composed and reduce panic"}},
    {"question": "My attitude toward rules is:", "options": {"Choleric": "Rules should support results", "Sanguine": "Rules should allow freedom and expression", "Melancholic": "Rules should be clear, fair, and followed", "Phlegmatic": "Rules should keep peace and order"}},
    {"question": "When learning something new, I prefer:", "options": {"Choleric": "Practical application and quick mastery", "Sanguine": "Interactive and engaging learning", "Melancholic": "Deep study and structured materials", "Phlegmatic": "Step-by-step learning without pressure"}},
    {"question": "In friendship, I value:", "options": {"Choleric": "Loyalty and strength", "Sanguine": "Fun and frequent interaction", "Melancholic": "Trust and emotional depth", "Phlegmatic": "Peace and dependability"}},
    {"question": "My energy level is usually:", "options": {"Choleric": "High when pursuing goals", "Sanguine": "High around people and activities", "Melancholic": "Focused but often mentally intense", "Phlegmatic": "Steady, calm, and moderate"}},
    {"question": "When something fails, I usually:", "options": {"Choleric": "Move quickly to correct it", "Sanguine": "Look for encouragement and a fresh start", "Melancholic": "Analyze what went wrong in detail", "Phlegmatic": "Accept it calmly and try again gradually"}},
    {"question": "My ideal role would allow me to:", "options": {"Choleric": "Lead, decide, and influence outcomes", "Sanguine": "Connect, inspire, and express creativity", "Melancholic": "Investigate, refine, and produce excellence", "Phlegmatic": "Support, stabilize, and help people"}},
    {"question": "I usually approach deadlines by:", "options": {"Choleric": "Driving hard until the task is done", "Sanguine": "Working with bursts of energy and optimism", "Melancholic": "Planning carefully to avoid mistakes", "Phlegmatic": "Keeping a steady pace and avoiding panic"}},
    {"question": "In love, I am likely to seek:", "options": {"Choleric": "Commitment, loyalty, and passion", "Sanguine": "Excitement, affection, and shared fun", "Melancholic": "Emotional depth, trust, and sincerity", "Phlegmatic": "Security, peace, and companionship"}},
    {"question": "My biggest professional value is:", "options": {"Choleric": "Impact", "Sanguine": "Connection", "Melancholic": "Excellence", "Phlegmatic": "Reliability"}},
    {"question": "When others are emotional, I tend to:", "options": {"Choleric": "Try to solve the problem quickly", "Sanguine": "Comfort them through warmth and expression", "Melancholic": "Listen deeply and think about the meaning", "Phlegmatic": "Remain calm and create emotional safety"}},
    {"question": "When choosing a career, I would prioritize:", "options": {"Choleric": "Authority, achievement, and growth", "Sanguine": "People, creativity, and variety", "Melancholic": "Purpose, expertise, and quality", "Phlegmatic": "Stability, service, and balance"}},
    {"question": "My natural pace is:", "options": {"Choleric": "Fast and urgent", "Sanguine": "Energetic and spontaneous", "Melancholic": "Careful and deliberate", "Phlegmatic": "Slow and steady"}},
    {"question": "I usually gain respect by being:", "options": {"Choleric": "Strong and decisive", "Sanguine": "Warm and engaging", "Melancholic": "Competent and thoughtful", "Phlegmatic": "Trustworthy and calm"}},
    {"question": "When I disagree with someone, I usually:", "options": {"Choleric": "State my position clearly", "Sanguine": "Try to keep the conversation friendly", "Melancholic": "Explain my reasoning carefully", "Phlegmatic": "Avoid making the disagreement bigger"}},
    {"question": "Overall, I want my life to be marked by:", "options": {"Choleric": "Achievement and influence", "Sanguine": "Joy and connection", "Melancholic": "Meaning and excellence", "Phlegmatic": "Peace and usefulness"}}
]

RESULTS = {
    "Choleric": {"title": "Choleric Temperament", "summary": "You are a natural driver, leader, and decision-maker.", "personality": "You are energetic, ambitious, decisive, confident, and action-oriented. You naturally prefer leadership, responsibility, and results.", "career": "Suitable career paths may include leadership, management, entrepreneurship, military or security roles, IT management, engineering, sales leadership, finance, law, or high-pressure professional environments.", "love": "In relationships, you seek passion, loyalty, intensity, and commitment. You may need to manage impatience, dominance, or conflict.", "advice": "Balance your assertiveness with patience, emotional awareness, and active listening."},
    "Sanguine": {"title": "Sanguine Temperament", "summary": "You are expressive, social, optimistic, and people-oriented.", "personality": "You are optimistic, lively, sociable, expressive, and people-oriented. You enjoy connection, fun, creativity, and active environments.", "career": "Suitable career paths may include public relations, sales, customer service, entertainment, hospitality, travel, marketing, media, design, or creative professions.", "love": "In relationships, you enjoy warmth, excitement, communication, and shared experiences. You may need stability and consistency from a partner.", "advice": "Improve focus, discipline, follow-through, and emotional consistency."},
    "Melancholic": {"title": "Melancholic Temperament", "summary": "You are analytical, thoughtful, quality-focused, and deeply reflective.", "personality": "You are thoughtful, analytical, introspective, detail-oriented, and quality-focused. You value meaning, accuracy, loyalty, and depth.", "career": "Suitable career paths may include auditing, accounting, cybersecurity, digital forensics, research, writing, healthcare, education, law, analysis, compliance, or technical specialist roles.", "love": "In relationships, you seek deep emotional connection, loyalty, honesty, and emotional openness. You may be sensitive to disappointment or inconsistency.", "advice": "Avoid excessive self-criticism, overthinking, perfectionism, and emotional withdrawal."},
    "Phlegmatic": {"title": "Phlegmatic Temperament", "summary": "You are calm, peaceful, reliable, and supportive.", "personality": "You are calm, reliable, thoughtful, peaceful, and patient. You prefer harmony, stability, and cooperative environments.", "career": "Suitable career paths may include teaching, counseling, human resources, administration, nursing, social work, community service, support roles, or wellness-related careers.", "love": "In relationships, you value peace, loyalty, stability, patience, and emotional safety. You usually avoid unnecessary conflict.", "advice": "Become more assertive, express your needs clearly, and take action when decisions are required."}
}

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            public_id TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            email TEXT,
            dominant TEXT NOT NULL,
            blend TEXT,
            choleric INTEGER NOT NULL,
            sanguine INTEGER NOT NULL,
            melancholic INTEGER NOT NULL,
            phlegmatic INTEGER NOT NULL,
            answers_json TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

@app.before_request
def before_request():
    init_db()

def login_required(view_func):
    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin_login"))
        return view_func(*args, **kwargs)
    return wrapped_view

def calculate_result(form_data):
    scores = {t: 0 for t in TEMPERAMENTS}
    answers = []
    for i, q in enumerate(QUESTIONS):
        answer = form_data.get(f"question_{i}")
        if answer in scores:
            scores[answer] += 1
        answers.append({"question": q["question"], "answer": answer})
    max_score = max(scores.values())
    dominant_types = [t for t, s in scores.items() if s == max_score]
    dominant = dominant_types[0]
    blend = " / ".join(dominant_types) if len(dominant_types) > 1 else None
    sorted_scores = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    return scores, answers, dominant, blend, sorted_scores

@app.route("/")
def index():
    return render_template("index.html", question_count=len(QUESTIONS))

@app.route("/quiz")
def quiz():
    return render_template("quiz.html", questions=QUESTIONS)

@app.route("/result", methods=["POST"])
def result():
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    if not name:
        flash("Please enter your name before submitting the quiz.")
        return redirect(url_for("quiz"))

    scores, answers, dominant, blend, sorted_scores = calculate_result(request.form)
    public_id = str(uuid.uuid4())
    created_at = datetime.utcnow().isoformat(timespec="seconds") + "Z"

    conn = get_db_connection()
    conn.execute(
        """
        INSERT INTO results (public_id, name, email, dominant, blend, choleric, sanguine, melancholic, phlegmatic, answers_json, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            public_id, name, email, dominant, blend,
            scores["Choleric"], scores["Sanguine"], scores["Melancholic"], scores["Phlegmatic"],
            json.dumps(answers), created_at
        )
    )
    conn.commit()
    conn.close()
    return redirect(url_for("view_result", public_id=public_id))

@app.route("/result/<public_id>")
def view_result(public_id):
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM results WHERE public_id = ?", (public_id,)).fetchone()
    conn.close()
    if row is None:
        abort(404)
    scores = {
        "Choleric": row["choleric"],
        "Sanguine": row["sanguine"],
        "Melancholic": row["melancholic"],
        "Phlegmatic": row["phlegmatic"],
    }
    sorted_scores = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    return render_template(
        "result.html",
        row=row,
        scores=scores,
        sorted_scores=sorted_scores,
        result=RESULTS[row["dominant"]],
        total_questions=len(QUESTIONS),
        share_url=request.url
    )

@app.route("/result/<public_id>/pdf")
def download_pdf(public_id):
    conn = get_db_connection()
    row = conn.execute("SELECT * FROM results WHERE public_id = ?", (public_id,)).fetchone()
    conn.close()
    if row is None:
        abort(404)

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Small", parent=styles["Normal"], fontSize=9, textColor=colors.grey))
    story = []

    result_data = RESULTS[row["dominant"]]
    story.append(Paragraph("Four Temperaments Quiz Result", styles["Title"]))
    story.append(Spacer(1, 12))
    story.append(Paragraph(f"Name: {row['name']}", styles["Normal"]))
    if row["email"]:
        story.append(Paragraph(f"Email: {row['email']}", styles["Normal"]))
    story.append(Paragraph(f"Date: {row['created_at']}", styles["Small"]))
    story.append(Spacer(1, 12))
    story.append(Paragraph(f"Dominant Temperament: {result_data['title']}", styles["Heading2"]))
    if row["blend"]:
        story.append(Paragraph(f"Blend: {row['blend']}", styles["Normal"]))
    story.append(Paragraph(result_data["summary"], styles["Normal"]))
    story.append(Spacer(1, 12))

    score_table = Table([
        ["Temperament", "Score"],
        ["Choleric", row["choleric"]],
        ["Sanguine", row["sanguine"]],
        ["Melancholic", row["melancholic"]],
        ["Phlegmatic", row["phlegmatic"]],
    ], hAlign="LEFT")
    score_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3a5f")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7),
    ]))
    story.append(score_table)
    story.append(Spacer(1, 16))

    for heading, key in [("Personality Analysis", "personality"), ("Career Direction", "career"), ("Love and Relationship Tendencies", "love"), ("Personal Growth Advice", "advice")]:
        story.append(Paragraph(heading, styles["Heading3"]))
        story.append(Paragraph(result_data[key], styles["Normal"]))
        story.append(Spacer(1, 8))

    story.append(Spacer(1, 12))
    story.append(Paragraph("Note: This quiz is for personal reflection and is not a clinical psychological assessment.", styles["Small"]))
    doc.build(story)
    buffer.seek(0)
    filename = f"temperament-result-{row['name'].replace(' ', '-')}.pdf"
    return send_file(buffer, mimetype="application/pdf", as_attachment=True, download_name=filename)

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        password = request.form.get("password", "")
        if password == ADMIN_PASSWORD:
            session["admin_logged_in"] = True
            return redirect(url_for("admin_dashboard"))
        flash("Invalid admin password.")
    return render_template("admin_login.html")

@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/admin")
@login_required
def admin_dashboard():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM results ORDER BY id DESC").fetchall()
    counts = conn.execute("SELECT dominant, COUNT(*) as count FROM results GROUP BY dominant").fetchall()
    conn.close()
    chart_counts = {t: 0 for t in TEMPERAMENTS}
    for c in counts:
        chart_counts[c["dominant"]] = c["count"]
    return render_template("admin_dashboard.html", rows=rows, chart_counts=chart_counts)

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
