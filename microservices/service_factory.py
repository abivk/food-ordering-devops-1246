import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path

from flask import Flask, request


def _normalize_value(value):
    if isinstance(value, (dict, list)):
        return json.dumps(value)
    return value


def create_crud_app(
    name,
    port,
    database_name,
    fields,
    required_fields,
    seed_records=None,
):
    app = Flask(name)

    default_database_path = Path(__file__).resolve().with_name(database_name)
    database_path = Path(os.environ.get("DATABASE_PATH", default_database_path))

    def connect_db():
        database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(database_path)
        connection.row_factory = sqlite3.Row
        return connection

    def initialize_db():
        columns = ", ".join(
            f"{column_name} {column_type} NOT NULL"
            for column_name, column_type in fields.items()
        )
        with closing(connect_db()) as db, db:
            db.execute(
                f"""
                CREATE TABLE IF NOT EXISTS records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    {columns}
                )
                """
            )
            if seed_records:
                count = db.execute("SELECT COUNT(*) AS count FROM records").fetchone()["count"]
                if count == 0:
                    column_names = list(fields)
                    placeholders = ", ".join("?" for _ in column_names)
                    db.executemany(
                        f"""
                        INSERT INTO records ({", ".join(column_names)})
                        VALUES ({placeholders})
                        """,
                        [
                            tuple(_normalize_value(record[column]) for column in column_names)
                            for record in seed_records
                        ],
                    )

    def rows_to_dicts(rows):
        result = []
        for row in rows:
            item = dict(row)
            for key, value in item.items():
                if isinstance(value, str) and value.startswith(("{", "[")):
                    try:
                        item[key] = json.loads(value)
                    except json.JSONDecodeError:
                        pass
            result.append(item)
        return result

    def missing_fields(payload):
        return [field for field in required_fields if field not in payload]

    initialize_db()

    @app.get("/")
    def list_records():
        with closing(connect_db()) as db:
            rows = db.execute("SELECT * FROM records ORDER BY id").fetchall()
        return rows_to_dicts(rows)

    @app.get("/health")
    def health():
        with closing(connect_db()) as db:
            db.execute("SELECT 1").fetchone()
        return {"status": "ok", "service": name}

    @app.post("/")
    def create_record():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return {"error": "JSON body is required"}, 400
        missing = missing_fields(payload)
        if missing:
            return {"error": f"Missing required fields: {', '.join(missing)}"}, 400

        allowed_payload = {
            key: _normalize_value(payload[key])
            for key in fields
            if key in payload
        }
        column_names = list(allowed_payload)
        placeholders = ", ".join("?" for _ in column_names)
        values = tuple(allowed_payload[column] for column in column_names)

        with closing(connect_db()) as db, db:
            cursor = db.execute(
                f"""
                INSERT INTO records ({", ".join(column_names)})
                VALUES ({placeholders})
                """,
                values,
            )
            record_id = cursor.lastrowid
        return {"id": record_id, "message": f"{name} created"}, 201

    @app.get("/<int:record_id>")
    def get_record(record_id):
        with closing(connect_db()) as db:
            row = db.execute(
                "SELECT * FROM records WHERE id = ?", (record_id,)
            ).fetchone()
        if row is None:
            return {"error": "Record not found"}, 404
        return rows_to_dicts([row])[0]

    @app.route("/<int:record_id>", methods=["PUT", "PATCH"])
    def update_record(record_id):
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return {"error": "JSON body is required"}, 400

        updates = {
            key: _normalize_value(payload[key])
            for key in fields
            if key in payload
        }
        if not updates:
            return {"error": "No valid fields supplied"}, 400

        assignments = ", ".join(f"{key} = ?" for key in updates)
        values = tuple(updates.values()) + (record_id,)
        with closing(connect_db()) as db, db:
            cursor = db.execute(
                f"UPDATE records SET {assignments} WHERE id = ?",
                values,
            )
        if cursor.rowcount == 0:
            return {"error": "Record not found"}, 404

        with closing(connect_db()) as db:
            row = db.execute(
                "SELECT * FROM records WHERE id = ?", (record_id,)
            ).fetchone()
        return rows_to_dicts([row])[0]

    @app.delete("/<int:record_id>")
    def delete_record(record_id):
        with closing(connect_db()) as db, db:
            cursor = db.execute("DELETE FROM records WHERE id = ?", (record_id,))
        if cursor.rowcount == 0:
            return {"error": "Record not found"}, 404
        return {"message": f"{name} deleted"}

    app.config["SERVICE_PORT"] = port
    app.config["DATABASE_PATH"] = str(database_path)
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024
    return app
