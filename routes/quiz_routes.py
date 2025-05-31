from flask import Blueprint, render_template, request, redirect, url_for, session, current_app
from collections import defaultdict
from db import get_conn, save_answer
import random

quiz_bp = Blueprint("quiz", __name__)

@quiz_bp.route("/", methods=["GET", "POST"])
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
        return redirect(url_for("quiz.quiz"))

    QUESTIONS = current_app.config["QUESTIONS"]

    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT question_id, correct FROM answers")
            all_answers = cur.fetchall()

    stats_by_qid = defaultdict(lambda: {"total": 0, "correct": 0})
    for row in all_answers:
        stats_by_qid[row["question_id"]]["total"] += 1
        if row["correct"]:
            stats_by_qid[row["question_id"]]["correct"] += 1

    weighted_questions = []
    for q in QUESTIONS:
        qid = q["id"]
        stats = stats_by_qid.get(qid, {"total": 0, "correct": 0})
        total = stats["total"]
        correct = stats["correct"]
        incorrect = total - correct

        if total == 0:
            weight = 5
        elif incorrect > correct:
            weight = 6
        elif incorrect == correct:
            weight = 3
        else:
            weight = 1

        weighted_questions.extend([q] * weight)

    question = random.choice(weighted_questions) if weighted_questions else random.choice(QUESTIONS)
    question["shuffled_answers"] = question["options"][:]
    random.shuffle(question["shuffled_answers"])

    return render_template("quiz.html", question=question)
