from flask import Blueprint, request, redirect, session, send_file
from db import get_conn
import io

db_bp = Blueprint("db", __name__)


def get_all_table_names(cur):
    cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'")
    return [row['table_name'] for row in cur.fetchall()]


def generate_create_table(cur, table):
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

        # Sonderfall: SERIAL
        if col_name == "id" and default and 'nextval' in default:
            line = f'  "{col_name}" SERIAL'
        else:
            line = f'  "{col_name}" {data_type}'
            if default:
                line += f" DEFAULT {default}"

        if not is_nullable:
            line += " NOT NULL"

        col_defs.append(line)

    return f'CREATE TABLE IF NOT EXISTS "{table}" (\n' + ",\n".join(col_defs) + "\n);\n\n"


def generate_insert_statements(cur, table):
    cur.execute(f'SELECT * FROM "{table}"')
    rows = cur.fetchall()
    if not rows:
        return ""

    columns = rows[0].keys()
    lines = []
    for row in rows:
        values = []
        for col in columns:
            val = row[col]
            if val is None:
                values.append("NULL")
            else:
                safe_val = str(val).replace("'", "''")  # do the replace *outside* the f-string
                values.append(f"'{safe_val}'")          # now use f-string safely

        lines.append(
            f'INSERT INTO "{table}" ({", ".join(columns)}) VALUES ({", ".join(values)});'
        )
    return "\n".join(lines) + "\n\n"


@db_bp.route("/export_db")
def export_db():
    if "user" not in session:
        return redirect("/login")

    output = io.StringIO()

    with get_conn() as conn:
        with conn.cursor() as cur:
            tables = get_all_table_names(cur)

            output.write("-- DROP TABLES\n\n")
            for table in tables:
                output.write(f'DROP TABLE IF EXISTS "{table}" CASCADE;\n')

            output.write("\n-- TABLE DEFINITIONS\n\n")
            for table in tables:
                output.write(generate_create_table(cur, table))

            output.write("-- INSERT DATA\n\n")
            for table in tables:
                output.write(generate_insert_statements(cur, table))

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
