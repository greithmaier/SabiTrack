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
            cur.execute("""
                CREATE TABLE IF NOT EXISTS daily_routine (
                    id SERIAL PRIMARY KEY,
                    date DATE NOT NULL DEFAULT CURRENT_DATE,
                    user_id TEXT NOT NULL,
                    no_pm TEXT,
                    intercourse_break TEXT,
                    intercourse_today TEXT,
                    mobile_limit TEXT,
                    laptop_limit TEXT,
                    UNIQUE (date, user_id)
                );
            """)
        conn.commit()


def save_daily_routine(user_id, data):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO daily_routine (user_id, no_pm, intercourse_break, intercourse_today, mobile_limit, laptop_limit)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (date, user_id) DO NOTHING;
            """, (
                user_id,
                data["no_pm"],
                data["intercourse_break"],
                data["intercourse_today"],
                data["mobile_limit"],
                data["laptop_limit"],
            ))
        conn.commit()


def has_routine_today(user_id):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT 1 FROM daily_routine
                WHERE user_id = %s AND date = CURRENT_DATE;
            """, (user_id,))
            return cur.fetchone() is not None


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
