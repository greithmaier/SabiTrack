from flask import Blueprint, request, redirect, session, render_template

auth_bp = Blueprint("auth", __name__)

USERNAME = "gunther"
PASSWORD = "mu123"

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form["username"] == USERNAME and request.form["password"] == PASSWORD:
            session["user"] = USERNAME
            return redirect("/")
        else:
            return "Invalid credentials", 401
    return render_template("login.html")

@auth_bp.route("/logout")
def logout():
    session.pop("user", None)
    return redirect("/login")
