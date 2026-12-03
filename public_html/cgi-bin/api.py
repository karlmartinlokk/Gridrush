#!/usr/bin/env python3
"""Gridrushi API CGI-skript ülikooli serveri jaoks"""

import json
import os
import sys
import traceback
from http import HTTPStatus
from pathlib import Path

JUUR = Path(__file__).resolve().parents[2]
ANDMEKAUST = None


def saada(status, andmed, lisapaised=()):
    keha = json.dumps(andmed, ensure_ascii=False).encode("utf-8")

    paised = [
        f"Status: {status} {HTTPStatus(status).phrase}",
        "Content-Type: application/json; charset=utf-8",
        "Cache-Control: no-store",
        f"Content-Length: {len(keha)}",
        *lisapaised,
    ]

    valjund = sys.stdout.buffer
    valjund.write(("\r\n".join(paised) + "\r\n\r\n").encode("utf-8"))
    valjund.write(keha)
    valjund.flush()


def main():
    sys.path.insert(0, str(JUUR))

    if ANDMEKAUST:
        os.environ["GRIDRUSH_DATA"] = ANDMEKAUST

    from gridrush.api import MAX_PIKKUS, kasitle, kupsis
    from gridrush.statistics import loo_tabelid

    loo_tabelid()

    meetod = os.environ.get("REQUEST_METHOD", "GET")

    try:
        pikkus = int(os.environ.get("CONTENT_LENGTH") or 0)
    except ValueError:
        pikkus = 0

    keha = b""

    if meetod == "POST" and pikkus > 0:
        keha = sys.stdin.buffer.read(min(pikkus, MAX_PIKKUS + 1))

    status, andmed, uus_tunnus = kasitle(
        meetod,
        os.environ.get("PATH_INFO", ""),
        os.environ.get("QUERY_STRING", ""),
        keha,
        os.environ.get("HTTP_COOKIE", "")
    )

    lisapaised = []

    if uus_tunnus:
        lisapaised.append("Set-Cookie: " + kupsis(
            uus_tunnus,
            os.environ.get("SCRIPT_NAME", "/"),
            os.environ.get("HTTPS", "").lower() == "on"
        ))

    saada(status, andmed, lisapaised)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        saada(500, {"error": "Serveri viga."})
