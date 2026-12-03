"""Loob ja suhtleb andmebaasiga."""

import getpass
import os
import sqlite3
from datetime import datetime
from pathlib import Path
from gridrush.day_filter import EESTI_AEG, paeva_piirid

VEEBIANDMED = Path("/var/lib/web_data")


def leia_andmekaust():
    if os.environ.get("GRIDRUSH_DATA"):
        return Path(os.environ["GRIDRUSH_DATA"])

    try:
        serveris = VEEBIANDMED / getpass.getuser()

        if serveris.is_dir():
            return serveris

    except OSError:
        pass

    return Path(__file__).resolve().parent.parent / "data"


ANDMEKAUST = leia_andmekaust()
DB_PATH = ANDMEKAUST / "gridrush.sqlite3"


# Loob ühenduse andmebaasiga ja vajadusel elektrihindade tabeli
# Ühenduse peab sulgema väljakutsuja.
def yhenda():
    DB_PATH.parent.mkdir(exist_ok=True)
    db = sqlite3.connect(DB_PATH)

    db.execute("""
        CREATE TABLE IF NOT EXISTS electricity_prices (
            timestamp INTEGER PRIMARY KEY,
            price REAL NOT NULL
        )
    """)

    return db


def vanim_hind():
    db = yhenda()

    try:
        return db.execute("""
            SELECT timestamp, price
            FROM electricity_prices
            ORDER BY timestamp ASC
            LIMIT 1
        """).fetchone()

    finally:
        db.close()


# Salvestab elektrihinnad andmebaasi ja tagastab uute kirjete arvu
def salvesta_hinnad(hinnad):
    db = yhenda()

    try:
        enne = db.total_changes

        # INSERT OR IGNORE jätab juba olemasoleva timestambiga kirjed vahele
        db.executemany(
            "INSERT OR IGNORE INTO electricity_prices "
            "(timestamp, price) VALUES (?, ?)",
            [(h["timestamp"], h["price"]) for h in hinnad]
        )

        db.commit()
        return db.total_changes - enne

    finally:
        db.close()


def loe_paev(paev):
    algus, lopp = paeva_piirid(paev)
    db = yhenda()

    try:
        read = db.execute(
            "SELECT timestamp, price FROM electricity_prices "
            "WHERE timestamp >= ? AND timestamp < ? "
            "ORDER BY timestamp",
            (int(algus.timestamp()), int(lopp.timestamp()))
        ).fetchall()

        return [
            {"timestamp": aeg, "price": hind}
            for aeg, hind in read
        ]

    finally:
        db.close()


# Tagastab andmebaasi hinnakirjete koguarvu ja uusima timestambi
def statistika():
    db = yhenda()

    try:
        return db.execute(
            "SELECT COUNT(*), MAX(timestamp) "
            "FROM electricity_prices"
        ).fetchone()

    finally:
        db.close()


# Leiab kõik täielike, 15-minutiliste hinnakirjetega Eesti kalendripäevad
# ja iga päeva hinnaamplituudi (max - min).
def paevade_amplituudid():
    db = yhenda()
    paevade_kirjed = {}

    try:
        for aeg, hind in db.execute(
            "SELECT timestamp, price FROM electricity_prices "
            "ORDER BY timestamp"
        ):
            paev = datetime.fromtimestamp(aeg, EESTI_AEG).date()
            paevade_kirjed.setdefault(paev, []).append((aeg, hind))
    finally:
        db.close()

    amplituudid = {}

    for paev, kirjed in paevade_kirjed.items():
        algus, lopp = paeva_piirid(paev)
        oodatud = list(range(
            int(algus.timestamp()), int(lopp.timestamp()), 900
        ))
        ajatemplid = [aeg for aeg, _ in kirjed]

        # Välistame puudulikud ja kellakeeramise tõttu eripikkusega päevad.
        if len(oodatud) == 96 and ajatemplid == oodatud:
            hinnad = [hind for _, hind in kirjed]
            amplituudid[paev.isoformat()] = max(hinnad) - min(hinnad)

    return amplituudid

