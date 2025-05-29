from flask import Flask, render_template, request, redirect, session, url_for, send_file
from db import init_db, save_answer, get_stats, get_conn
from collections import defaultdict, Counter
from datetime import datetime, timedelta
import json
import random
import io

init_db()

USERNAME = "gunther"
PASSWORD = "mu123"

app = Flask(__name__)
app.secret_key = "mu-is-the-gate"  # keep secret in prod

with open("questions.json") as f:
    QUESTIONS = json.load(f)

@app.route("/", methods=["GET", "POST"])
def quiz():
    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":
        q_id = request.form["q_id"]
        k_a = request.form["k_a"]
        correct = request.form["correct"]
        user_answer = request.form["answer"]
        is_correct = (user_answer == correct)
        save_answer(q_id, k_a, is_correct)
        return redirect(url_for("quiz"))

    # Hole alle bisherigen Antworten
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT question_id, correct FROM answers")
            all_answers = cur.fetchall()

    # Baue Statistiken pro Frage
    stats_by_qid = defaultdict(lambda: {"total": 0, "correct": 0})
    for row in all_answers:
        stats_by_qid[row["question_id"]]["total"] += 1
        if row["correct"]:
            stats_by_qid[row["question_id"]]["correct"] += 1

    # Baue gewichtete Liste
    weighted_questions = []
    for q in QUESTIONS:
        qid = q["id"]
        stats = stats_by_qid.get(qid, {"total": 0, "correct": 0})

        if stats["total"] == 0:
            weight = 5  # noch nie beantwortet
        elif stats["correct"] < stats["total"]:
            weight = 3  # mindestens einmal falsch
        else:
            weight = 1  # immer korrekt

        weighted_questions.extend([q] * weight)

    # Falls alle gelöscht sind oder leere Datenbank
    if not weighted_questions:
        question = random.choice(QUESTIONS)
    else:
        question = random.choice(weighted_questions)

    # Antworten mischen
    shuffled_answers = question["answers"][:]
    random.shuffle(shuffled_answers)
    question["shuffled_answers"] = shuffled_answers

    return render_template("quiz.html", question=question)



@app.route("/stats")
def stats():
    if "user" not in session:
        return redirect("/login")

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT question_id, knowledge_area, correct, timestamp
                FROM answers
            """)
            rows = cur.fetchall()

    by_week = defaultdict(lambda: {"correct": 0, "total": 0})
    by_week_ka = defaultdict(lambda: defaultdict(lambda: {"correct": 0, "total": 0}))

    for row in rows:
        q_id = row["question_id"]
        k_a = row["knowledge_area"]
        is_correct = row["correct"]
        timestamp = row["timestamp"]
        
        ts = timestamp if isinstance(timestamp, datetime) else datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S')

        year, week, _ = ts.isocalendar()
        label = f"KW-{week:02d}"

        by_week[label]["total"] += 1
        by_week[label]["correct"] += int(is_correct)

        by_week_ka[label][k_a]["total"] += 1
        by_week_ka[label][k_a]["correct"] += int(is_correct)

    weekly_scores = [
        {"week": week, "percentage": round((data["correct"] / data["total"]) * 100, 1) if data["total"] > 0 else 0}
        for week, data in sorted(by_week.items())
    ]

    ka_scores = defaultdict(list)
    weeks_sorted = sorted(by_week.keys())

    for ka in sorted({ka for wk in by_week_ka.values() for ka in wk}):
        for week in weeks_sorted:
            data = by_week_ka[week].get(ka, {"correct": 0, "total": 0})
            pct = round((data["correct"] / data["total"]) * 100, 1) if data["total"] > 0 else 0
            ka_scores[ka].append(pct)

        # Neue Tagesstatistik (letzte 7 Tage)
    today = datetime.today()
    # Heute ganz rechts, davor die 6 vorherigen Tage
    rolling_days = [(today - timedelta(days=i)).strftime('%a') for i in range(6, -1, -1)]

    by_day = defaultdict(lambda: {"correct": 0, "total": 0})

    for row in rows:
        ts = row["timestamp"]
        ts = ts if isinstance(ts, datetime) else datetime.strptime(ts, '%Y-%m-%d %H:%M:%S')
        day_diff = (today.date() - ts.date()).days
        if 0 <= day_diff < 7:
            label = ts.strftime('%a')  # Mo, Di, Mi, ...
            by_day[label]["total"] += 1
            by_day[label]["correct"] += int(row["correct"])

    day_stats = []
    for label in rolling_days:
        total = by_day[label]["total"]
        correct = by_day[label]["correct"]
        percentage = round((correct / total) * 100, 1) if total > 0 else 0
        day_stats.append({
            "day": label,
            "percentage": percentage,
            "total": total
        })

    return render_template("stats.html", 
        weekly_scores=weekly_scores, 
        weeks=weeks_sorted, 
        ka_scores=ka_scores,
        day_stats=day_stats
    )


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form["username"] == USERNAME and request.form["password"] == PASSWORD:
            session["user"] = USERNAME
            return redirect("/")
        else:
            return "Invalid credentials", 401
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/login")

@app.route("/import_db", methods=["GET", "POST"])
def import_db():
    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":
        f = request.files.get('file')
        if not f:
            return "No file", 400

        content = f.stream.read().decode()
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM answers")  # clear existing entries
                cur.copy_expert("COPY answers FROM STDIN WITH CSV HEADER", io.StringIO(content))
            conn.commit()

        return redirect("/stats")

    return '''
        <h2>Upload DB dump (CSV)</h2>
        <form method="post" enctype="multipart/form-data">
            <input type="file" name="file" accept=".csv" required>
            <button type="submit">Upload</button>
        </form>
    '''

@app.route("/export_db")
def export_db():
    if "user" not in session:
        return redirect("/login")
    with get_conn() as conn:
        with conn.cursor() as cur:
            output = io.StringIO()
            cur.copy_expert("COPY answers TO STDOUT WITH CSV HEADER", output)
            output.seek(0)
            return send_file(
                io.BytesIO(output.read().encode()),
                download_name="quizmu_export.csv",
                as_attachment=True,
                mimetype='text/csv'
            )

@app.route("/clear_db")
def clear_db():
    if "user" not in session:
        return redirect("/login")
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM answers")
        conn.commit()
    return redirect("/stats")

if __name__ == "__main__":
    app.run(debug=True)
