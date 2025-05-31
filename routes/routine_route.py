from flask import Blueprint, render_template, request, session, redirect
from db import save_daily_routine, has_routine_today

routine_bp = Blueprint("routine", __name__, url_prefix="/routine")

@routine_bp.route("/", methods=["GET", "POST"])
def routine():
    if "user" not in session:
        return redirect("/login")

    user_id = session["user"]

    if request.method == "POST":
        data = {
            "no_pm": request.form["no_pm"],
            "intercourse_break": request.form["intercourse_break"],
            "intercourse_today": request.form["intercourse_today"],
            "mobile_limit": request.form["mobile_limit"],
            "laptop_limit": request.form["laptop_limit"],
        }
        save_daily_routine(user_id, data)
        return render_template("routine.html", already_submitted=True)

    already = has_routine_today(user_id)
    return render_template("routine.html", already_submitted=already)
