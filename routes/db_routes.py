from flask import Blueprint, request, redirect, session, send_file
from db import get_conn
import io

db_bp = Blueprint("db", __name__)

@db_bp.route("/import_db", methods=["GET", "POST"])
def import_db():
    if "user" not in session:
        return redirect("/login")
    if request.method == "POST":
        f = request.files.get("file")
        if not f:
            return "No file", 400
        content = f.stream.read().decode()
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM answers")
                cur.copy_expert("COPY answers FROM STDIN WITH CSV HEADER", io.StringIO(content))
            conn.commit()
        return redirect("/stats")
    return '''
        <h2>Upload DB dump (CSV)</h2>
        <form method="post" enctype="multipart/form-data">
            <input type="file" name="file" accept=".csv" required>
            <button type="submit">Upload</button>
        </form>
    '''

@db_bp.route("/export_db")
def export_db():
    if "user" not in session:
        return redirect("/login")
    with get_conn() as conn:
        with conn.cursor() as cur:
            output = io.StringIO()
            cur.copy_expert("COPY answers TO STDOUT WITH CSV HEADER", output)
            output.seek(0)
            return send_file(
                io.BytesIO(output.read().encode()),
                download_name="quizmu_export.csv",
                as_attachment=True,
                mimetype="text/csv"
            )

@db_bp.route("/clear_db")
def clear_db():
    if "user" not in session:
        return redirect("/login")
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM answers")
        conn.commit()
    return redirect("/stats")
