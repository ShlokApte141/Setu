"""SQLite storage for translation history and feedback.

Every query uses ? placeholders (parameterized SQL), never string joining,
so user text can never change the meaning of a query.
"""
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone


class DatabaseError(RuntimeError):
    """Something went wrong with the database. The message is safe to show."""


def get_db_path():
    return os.getenv("SETU_DB_PATH", "setu.db")


def _connect():
    connection = sqlite3.connect(get_db_path())
    connection.row_factory = sqlite3.Row  # rows behave like dictionaries
    return connection


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def init_db():
    """Create the tables if they do not exist yet."""
    try:
        with closing(_connect()) as connection, connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS translations (
                       id INTEGER PRIMARY KEY AUTOINCREMENT,
                       created_at TEXT NOT NULL,
                       source_lang TEXT NOT NULL,
                       target_lang TEXT NOT NULL,
                       style TEXT NOT NULL,
                       source_text TEXT NOT NULL,
                       translated_text TEXT NOT NULL)"""
            )
            connection.execute(
                """CREATE TABLE IF NOT EXISTS feedback (
                       id INTEGER PRIMARY KEY AUTOINCREMENT,
                       created_at TEXT NOT NULL,
                       translation_id INTEGER,
                       rating INTEGER NOT NULL,
                       comment TEXT,
                       source_lang TEXT NOT NULL,
                       target_lang TEXT NOT NULL,
                       style TEXT NOT NULL)"""
            )
    except sqlite3.Error as error:
        raise DatabaseError("Could not set up the database.") from error


def save_translation(source_lang, target_lang, style, source_text, translated_text):
    """Store one translation and return its id."""
    try:
        with closing(_connect()) as connection, connection:
            cursor = connection.execute(
                "INSERT INTO translations (created_at, source_lang, target_lang, style,"
                " source_text, translated_text) VALUES (?, ?, ?, ?, ?, ?)",
                (_now(), source_lang, target_lang, style, source_text, translated_text),
            )
            return cursor.lastrowid
    except sqlite3.Error as error:
        raise DatabaseError("Could not save the translation.") from error


def get_history(limit=20):
    """Return the newest saved translations first."""
    try:
        with closing(_connect()) as connection:
            rows = connection.execute(
                "SELECT id, created_at, source_lang, target_lang, style, source_text,"
                " translated_text FROM translations ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [dict(row) for row in rows]
    except sqlite3.Error as error:
        raise DatabaseError("Could not read the history.") from error


def delete_history():
    """Delete all saved translations. Returns how many were deleted."""
    try:
        with closing(_connect()) as connection, connection:
            cursor = connection.execute("DELETE FROM translations")
            connection.execute("UPDATE feedback SET translation_id = NULL")
            return cursor.rowcount
    except sqlite3.Error as error:
        raise DatabaseError("Could not delete the history.") from error


def save_feedback(rating, comment, source_lang, target_lang, style, translation_id=None):
    """Store one feedback entry and return its id."""
    try:
        with closing(_connect()) as connection, connection:
            cursor = connection.execute(
                "INSERT INTO feedback (created_at, translation_id, rating, comment,"
                " source_lang, target_lang, style) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (_now(), translation_id, rating, comment, source_lang, target_lang, style),
            )
            return cursor.lastrowid
    except sqlite3.Error as error:
        raise DatabaseError("Could not save the feedback.") from error


def count_feedback():
    try:
        with closing(_connect()) as connection:
            return connection.execute("SELECT COUNT(*) FROM feedback").fetchone()[0]
    except sqlite3.Error as error:
        raise DatabaseError("Could not read the feedback.") from error