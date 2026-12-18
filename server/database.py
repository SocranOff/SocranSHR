import sqlite3
from contextlib import contextmanager

from config import DATABASE_PATH


@contextmanager
def connect():
    db = sqlite3.connect(DATABASE_PATH)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys = ON")
        with db:
            yield db
    finally:
        db.close()


def init_db():
    with connect() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS links (
                id INTEGER PRIMARY KEY,
                user_id INTEGER NOT NULL,
                original_url TEXT NOT NULL,
                short_code TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                created_at DATETIME NOT NULL
            );
            CREATE TABLE IF NOT EXISTS clicks (
                id INTEGER PRIMARY KEY,
                link_id INTEGER NOT NULL REFERENCES links(id) ON DELETE CASCADE,
                clicked_at DATETIME NOT NULL
            );
            CREATE INDEX IF NOT EXISTS user_links ON links(user_id, id DESC);
            CREATE INDEX IF NOT EXISTS link_dates ON clicks(link_id, clicked_at);
        """)
