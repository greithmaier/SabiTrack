import sqlite3

def init_db():
    with sqlite3.connect("quiz.db") as conn:
        c = conn.cursor()
        c.execute("""
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question_id TEXT,
            user_answer TEXT,
            correct INTEGER,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
        """)
        conn.commit()

def save_result(q_id, answer, correct):
    with sqlite3.connect("quiz.db") as conn:
        c = conn.cursor()
        c.execute("INSERT INTO results (question_id, user_answer, correct) VALUES (?, ?, ?)",
                  (q_id, answer, int(correct)))
        conn.commit()

def get_stats():
    with sqlite3.connect("quiz.db") as conn:
        c = conn.cursor()
        c.execute("SELECT COUNT(*), SUM(correct) FROM results")
        total, correct = c.fetchone()
        return {"total": total or 0, "correct": correct or 0}
