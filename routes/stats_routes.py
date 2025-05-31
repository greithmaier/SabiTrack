from flask import Blueprint, render_template, session, redirect
from db import get_conn
from collections import defaultdict
from datetime import datetime, timedelta

stats_bp = Blueprint("stats", __name__)

@stats_bp.route("/stats")
def stats():
    if "user" not in session:
        return redirect("/login")

    with get_conn() as conn:
        with conn.cursor() as cur:
            # Existing query for quiz answers
            cur.execute("""
                SELECT question_id, knowledge_area, correct, timestamp
                FROM answers
            """)
            rows = cur.fetchall()

            # New: Query routine data (adjust table/column names to your schema)
            cur.execute("""
                SELECT question_id, answer, timestamp
                FROM routine_answers
            """)
            routine_rows = cur.fetchall()

    # Existing processing for quiz answers
    by_week = defaultdict(lambda: {"correct": 0, "total": 0})
    by_week_ka = defaultdict(lambda: defaultdict(lambda: {"correct": 0, "total": 0}))

    for row in rows:
        k_a = row["knowledge_area"]
        ts = row["timestamp"] if isinstance(row["timestamp"], datetime) else datetime.strptime(row["timestamp"], '%Y-%m-%d %H:%M:%S')
        label = f"KW-{ts.isocalendar()[1]:02d}"
        by_week[label]["total"] += 1
        by_week[label]["correct"] += int(row["correct"])
        by_week_ka[label][k_a]["total"] += 1
        by_week_ka[label][k_a]["correct"] += int(row["correct"])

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

    today = datetime.today()
    rolling_days = [(today - timedelta(days=i)).strftime('%a') for i in range(6, -1, -1)]
    by_day = defaultdict(lambda: {"correct": 0, "total": 0})

    for row in rows:
        ts = row["timestamp"] if isinstance(row["timestamp"], datetime) else datetime.strptime(row["timestamp"], '%Y-%m-%d %H:%M:%S')
        day_diff = (today.date() - ts.date()).days
        if 0 <= day_diff < 7:
            label = ts.strftime('%a')
            by_day[label]["total"] += 1
            by_day[label]["correct"] += int(row["correct"])

    day_stats = []
    for label in rolling_days:
        total = by_day[label]["total"]
        correct = by_day[label]["correct"]
        percentage = round((correct / total) * 100, 1) if total > 0 else 0
        day_stats.append({"day": label, "percentage": percentage, "total": total})

    # === NEW: process routine data ===
    # Aggregate routine answers by date (sum of positive answers per day)
    routine_by_day = defaultdict(int)

    for r in routine_rows:
        ts = r["timestamp"] if isinstance(r["timestamp"], datetime) else datetime.strptime(r["timestamp"], '%Y-%m-%d %H:%M:%S')
        day_str = ts.strftime('%Y-%m-%d')
        # Assuming `answer` is boolean/int: 1 for done, 0 for not done
        routine_by_day[day_str] += int(r["answer"])

    # Convert dict to sorted list for template
    routine_stats = []
    for day in sorted(routine_by_day.keys()):
        routine_stats.append({"day": day, "score": routine_by_day[day]})

    return render_template(
        "stats.html",
        weekly_scores=weekly_scores,
        weeks=weeks_sorted,
        ka_scores=ka_scores,
        day_stats=day_stats,
        routine_stats=routine_stats  # <-- pass routine data here
    )
