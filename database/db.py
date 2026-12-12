import sqlite3
from pathlib import Path

from flask import current_app


def get_db():
    db = sqlite3.connect(current_app.config["DATABASE_PATH"])
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def init_db():
    db_path = Path(current_app.config["DATABASE_PATH"])
    db_path.parent.mkdir(parents=True, exist_ok=True)
    schema_path = Path(__file__).with_name("schema.sql")
    with sqlite3.connect(db_path) as connection:
        connection.executescript(schema_path.read_text())


def query_db(query, args=(), one=False):
    db = get_db()
    try:
        rows = db.execute(query, args).fetchall()
        return (rows[0] if rows else None) if one else rows
    finally:
        db.close()


def execute_db(query, args=()):
    db = get_db()
    try:
        cursor = db.execute(query, args)
        db.commit()
        return cursor.lastrowid
    finally:
        db.close()
