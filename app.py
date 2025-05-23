from flask import Flask, render_template, request, redirect, session, url_for
from db import init_db, save_answer, get_stats
import json
import random
from db import init_db
init_db()

USERNAME = "gunther"
PASSWORD = "mu123"

app = Flask(__name__)
app.secret_key = "mu-is-the-gate"  # keep secret in prod
init_db()

with open("questions.json") as f:
    QUESTIONS = json.load(f)

@app.route("/")
def quiz():
    if "user" not in session:
        return redirect("/login")
    question = random.choice(QUESTIONS)
    return render_template("quiz.html", question=question)

@app.route("/submit", methods=["POST"])
def submit():
    if "user" not in session:
        return redirect("/login")
    q_id = request.form["q_id"]
    k_a = request.form["k_a"]
    correct = request.form["correct"]
    user_answer = request.form["answer"]
    is_correct = (user_answer == correct)
    save_answer(q_id, k_a, is_correct)
    return redirect("/")

@app.route("/stats")
def stats():
    if "user" not in session:
        return redirect("/login")
    data = get_stats()
    correct = data["correct"]
    total = data["total"]
    incorrect = total - correct
    return render_template("stats.html", correct=correct, incorrect=incorrect)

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

import io
from flask import send_file

@app.route("/export_db")
def export_db():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("COPY answers TO STDOUT WITH CSV HEADER")
            output = io.StringIO()
            cur.copy_expert("COPY answers TO STDOUT WITH CSV HEADER", output)
            output.seek(0)
            return send_file(io.BytesIO(output.read().encode()), 
                             download_name="quizmu_export.csv",
                             as_attachment=True,
                             mimetype='text/csv')


if __name__ == "__main__":
    app.run(debug=True)
