from flask import Flask
from db import init_db
import json

from routes.quiz_routes import quiz_bp
from routes.stats_routes import stats_bp
from routes.auth_routes import auth_bp
from routes.db_routes import db_bp
from routes.ring_route import ring_bp
from routes.routine_route import routine_bp

init_db()

app = Flask(__name__)
app.secret_key = "mu-is-the-gate"  # keep secret in prod

with open("questions.json") as f:
    QUESTIONS = json.load(f)

app.config["QUESTIONS"] = QUESTIONS

# Blueprints registrieren
app.register_blueprint(routine_bp)
app.register_blueprint(ring_bp)
app.register_blueprint(quiz_bp)
app.register_blueprint(stats_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(db_bp)

if __name__ == "__main__":
    app.run(debug=True)
