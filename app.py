from flask import Flask, render_template, request, redirect, session, url_for
from db import init_db, save_result, get_stats
import json
import random

app.secret_key = "mu-is-the-gate"  # keep secret in prod
USERNAME = "gunther"
PASSWORD = "mu123"


app = Flask(__name__)
init_db()

with open("questions.json") as f:
    QUESTIONS = json.load(f)

@app.route("/")
def quiz():
    question = random.choice(QUESTIONS)
    return render_template("quiz.html", question=question)

@app.route("/submit", methods=["POST"])
def submit():
    q_id = request.form["q_id"]
    correct = request.form["correct"]
    user_answer = request.form["answer"]
    is_correct = (user_answer == correct)
    save_result(q_id, user_answer, is_correct)
    return redirect("/")

@app.route("/stats")
def stats():
    data = get_stats()
    correct = data["correct"]
    total = data["total"]
    incorrect = total - correct
    return render_template("stats.html", correct=correct, incorrect=incorrect)

if __name__ == "__main__":
    app.run(debug=True)
