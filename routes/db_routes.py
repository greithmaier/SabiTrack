from flask import Blueprint, request, redirect, session, send_file
from db import get_conn
import io

db_bp = Blueprint("db", __name__)


@db_bp.route("/export_db")
def export_db():
    if "user" not in session:
        return redirect("/login")

    output = io.StringIO()
    with get_conn() as conn:
        with conn.cursor() as cur:
            output.write("-- DROP & CREATE TABLES\n\n")

            cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'")
            tables = [row['table_name'] for row in cur.fetchall()]

            for table in tables:
                output.write(f'DROP TABLE IF EXISTS "{table}" CASCADE;\n')

            output.write("\n-- TABLE DEFINITIONS\n\n")
            
            for table in tables:
                output.write(f"CREATE TABLE IF NOT EXISTS \"{table}\" (\n")
                cur.execute("""
                    SELECT column_name, data_type, is_nullable, column_default
                    FROM information_schema.columns
                    WHERE table_name = %s AND table_schema = 'public'
                    ORDER BY ordinal_position
                """, (table,))
                columns = cur.fetchall()
            
                col_defs = []
                for col in columns:
                    col_name = col["column_name"]
                    data_type = col["data_type"].upper()
                    is_nullable = col["is_nullable"] == "YES"
                    default = col["column_default"]
            
                    line = f'  "{col_name}" {data_type}'
                    # Spezielle Behandlung für SERIAL-Spalten
                    if col_name == "id" and default and 'nextval' in default:
                        line += " SERIAL"
                    elif default:
                        line += f" DEFAULT {default}"
                    if not is_nullable:
                        line += " NOT NULL"
                    col_defs.append(line)
            
                output.write(",\n".join(col_defs))
                output.write("\n);\n\n")


            output.write("-- INSERT DATA\n\n")
            for table in tables:
                cur.execute(f"SELECT * FROM {table}")
                rows = cur.fetchall()
                if not rows:
                    continue
                columns = rows[0].keys()
                for row in rows:
                    values = [repr(row[col]) if row[col] is not None else 'NULL' for col in columns]
                    values_str = ", ".join(values)
                    output.write(f'INSERT INTO "{table}" ({", ".join(columns)}) VALUES ({values_str});\n')

    output.seek(0)
    return send_file(
        io.BytesIO(output.read().encode()),
        download_name="quizmu_dump.sql",
        as_attachment=True,
        mimetype="application/sql"
    )


@db_bp.route("/import_db", methods=["GET", "POST"])
def import_db():
    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":
        f = request.files.get("file")
        if not f:
            return "No file", 400

        content = f.stream.read().decode()

        try:
            with get_conn() as conn:
                with conn.cursor() as cur:
                    cur.execute(content)
                conn.commit()
        except Exception as e:
            return f"Fehler beim Ausführen des SQL-Dumps: {str(e)}", 500

        return redirect("/stats")

    return '''
        <h2>Upload SQL Dump</h2>
        <form method="post" enctype="multipart/form-data">
            <input type="file" name="file" accept=".sql" required>
            <button type="submit">Upload</button>
        </form>
    '''
