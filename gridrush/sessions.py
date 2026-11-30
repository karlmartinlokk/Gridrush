"""Mänguseansside püsiv salvestamine päringute vahel."""

import pickle
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

SEANSSIDE_PATH = (
    Path(__file__).resolve().parent.parent / "data" / "sessions.sqlite3"
)
SEANSI_KESTUS = 7 * 24 * 60 * 60


class Seansihoidla:

    def __init__(self, db):
        self.db = db

    def leia(self, tunnus):
        if not tunnus:
            return None

        rida = self.db.execute(
            "SELECT game FROM sessions WHERE player_id = ?",
            (tunnus,)
        ).fetchone()

        return pickle.loads(rida[0]) if rida else None

    def salvesta(self, mang):
        self.db.execute(
            "INSERT OR REPLACE INTO sessions (player_id, game, last_access) "
            "VALUES (?, ?, ?)",
            (mang.player_id, pickle.dumps(mang), time.time())
        )

    def kustuta(self, tunnus):
        self.db.execute(
            "DELETE FROM sessions WHERE player_id = ?",
            (tunnus,)
        )


@contextmanager
def seansid():
    SEANSSIDE_PATH.parent.mkdir(exist_ok=True)
    db = sqlite3.connect(SEANSSIDE_PATH, timeout=30, isolation_level=None)

    try:
        db.execute("""
            CREATE TABLE IF NOT EXISTS sessions (
                player_id TEXT PRIMARY KEY,
                game BLOB NOT NULL,
                last_access REAL NOT NULL
            )
        """)

        db.execute("BEGIN IMMEDIATE")

        try:
            db.execute(
                "DELETE FROM sessions WHERE last_access < ?",
                (time.time() - SEANSI_KESTUS,)
            )

            yield Seansihoidla(db)

        except BaseException:
            db.execute("ROLLBACK")
            raise

        db.execute("COMMIT")

    finally:
        db.close()
