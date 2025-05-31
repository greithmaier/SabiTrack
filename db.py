import os
import psycopg2
import json
from psycopg2.extras import RealDictCursor
from datetime import datetime

DATABASE_URL = os.environ["DATABASE_URL"]

def get_conn():
    return psycopg2.connect(DATABASE_URL, cursor_factory=RealDictCursor)

def init_db():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS answers (
                    id SERIAL PRIMARY KEY,
                    question_id TEXT NOT NULL,
                    knowledge_area TEXT NOT NULL,
                    correct BOOLEAN NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)
        conn.commit()


def save_ring_data(data):
    print("---- RING-DATEN (SIMULIERTES INSERT) ----")
    print(json.dumps(data, indent=2, default=str))
    print("-----------------------------------------")


def save_answer(question_id, knowledge_area, correct):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("INSERT INTO answers (question_id, knowledge_area, correct) VALUES (%s, %s, %s)", (question_id, knowledge_area, correct))
        conn.commit()

def get_stats():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FILTER (WHERE correct) AS correct, COUNT(*) AS total FROM answers")
            return cur.fetchone()
