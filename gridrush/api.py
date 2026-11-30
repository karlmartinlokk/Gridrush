"""Gridrushi JSON API, mida kasutavad nii CGI-skript kui ka kohalik testserver."""

import json
import secrets
import sqlite3
from http import cookies
from urllib.parse import parse_qs

from gridrush.achievements import loe_saavutused
from gridrush.game import Kauplemismang, ManguViga
from gridrush.sessions import seansid
from gridrush.statistics import loe_statistika, mangija_olemas

KUPSISE_NIMI = "gridrush_session"
KUPSISE_KESTUS = 365 * 24 * 60 * 60
MAX_PIKKUS = 4096

GET_TEED = {"/stats", "/demo/state", "/demo/prices"}

POST_TEED = {
    "/demo/start",
    "/demo/reset",
    "/demo/trade",
    "/demo/cancel-order",
    "/demo/resume",
    "/demo/pause",
    "/demo/speed",
    "/demo/next-day",
    "/demo/buy-battery",
    "/demo/switch-battery",
    "/demo/buy-generator",
}


def loe_tunnus(kupsise_pais):
    purk = cookies.SimpleCookie()

    try:
        purk.load(kupsise_pais or "")
    except cookies.CookieError:
        return None

    seanss = purk.get(KUPSISE_NIMI)

    return seanss.value if seanss else None


def kupsis(tunnus, tee, https=False):
    osad = [
        f"{KUPSISE_NIMI}={tunnus}",
        f"Path={tee}",
        "HttpOnly",
        "SameSite=Lax",
        f"Max-Age={KUPSISE_KESTUS}",
    ]

    if https:
        osad.append("Secure")

    return "; ".join(osad)


class Kasitleja:

    def __init__(self, hoidla, tunnus):
        self.hoidla = hoidla
        self.tunnus = tunnus
        self.mang = hoidla.leia(tunnus)
        self.uus_tunnus = None

    def salvesta(self):
        if self.mang is not None:
            self.hoidla.salvesta(self.mang)

    def vasta(self, meetod, tee, paring, keha):
        if meetod == "GET" and tee in GET_TEED:
            return self.vasta_get(tee, paring)

        if meetod == "POST" and tee in POST_TEED:
            return 200, self.vasta_post(tee, keha)

        return 404, {"error": "Tundmatu API aadress."}

    def vasta_get(self, tee, paring):
        if tee == "/stats":
            return self.statistika(paring)

        if tee == "/demo/state":
            if self.mang is None:
                return 200, {"active": False}

            return 200, self.mang.seis()

        if self.mang is None:
            return 403, {"error": "Mäng pole alustatud."}

        return 200, self.mang.hinnad_nahtavad()

    def statistika(self, paring):
        scope = parse_qs(paring).get("scope", ["all"])[0]

        if scope not in ("all", "game"):
            return 400, {"error": "Vigane statistikaperiood."}

        try:
            if self.mang is not None:
                self.mang.seis()

            kogu_statistika = loe_statistika(self.tunnus)

            if scope == "game":
                statistika = loe_statistika(
                    self.tunnus,
                    game_id=self.mang.game_id if self.mang else 0
                )
            else:
                statistika = kogu_statistika

        except sqlite3.Error:
            return 503, {"error": "Statistika pole hetkel kättesaadav."}

        return 200, {
            "stats": statistika,
            "achievements": loe_saavutused(kogu_statistika),
            "active_game": self.mang is not None
        }

    def vasta_post(self, tee, keha):
        if len(keha) <= 0 or len(keha) > MAX_PIKKUS:
            raise ManguViga("Vigane päringu pikkus.")

        andmed = json.loads(keha.decode("utf-8"))

        if not isinstance(andmed, dict):
            raise ManguViga("Vigane päring.")

        if tee == "/demo/start":
            return self.alusta(andmed)

        if tee == "/demo/reset":
            return self.lopeta()

        mang = self.mang

        if mang is None:
            raise ManguViga("Mäng pole alustatud.")

        if tee == "/demo/trade":
            tulemus = mang.tehing(andmed.get("action"), andmed.get("quantity"))
        elif tee == "/demo/cancel-order":
            tulemus = mang.tuhista_korraldus()
        elif tee == "/demo/resume":
            tulemus = mang.jatka()
        elif tee == "/demo/pause":
            tulemus = mang.peata()
        elif tee == "/demo/speed":
            tulemus = mang.muuda_kiirust(andmed.get("speed"))
        elif tee == "/demo/buy-battery":
            mang.osta_aku(andmed.get("battery_id"))
            tulemus = mang.seis()
        elif tee == "/demo/switch-battery":
            mang.vaheta_aku(andmed.get("battery_id"))
            tulemus = mang.seis()
        elif tee == "/demo/buy-generator":
            tulemus = mang.osta_generaator(andmed.get("generator_id"))
        else:
            tulemus = mang.uus_paev()

        if tee in ("/demo/trade", "/demo/next-day"):
            tulemus["achievements"] = loe_saavutused(
                loe_statistika(mang.player_id)
            )

        return tulemus

    def alusta(self, andmed):
        if self.mang is not None and andmed.get("only_if_missing"):
            return self.mang.seis()

        mang = self.mang

        if mang is None:
            tunnus = self.tunnus

            if not mangija_olemas(tunnus):
                tunnus = secrets.token_urlsafe(32)

            mang = Kauplemismang(player_id=tunnus)

        tulemus = mang.alusta(andmed.get("difficulty", "keskmine"))

        if self.mang is None:
            self.mang = mang
            self.uus_tunnus = mang.player_id

        return tulemus

    def lopeta(self):
        if self.mang is not None:
            mang = self.mang
            self.mang = None
            self.hoidla.kustuta(mang.player_id)
            mang.peata()

        return {"active": False}


def kasitle(meetod, tee, paring, keha, kupsise_pais):
    with seansid() as hoidla:
        kasitleja = Kasitleja(hoidla, loe_tunnus(kupsise_pais))

        try:
            status, andmed = kasitleja.vasta(meetod, tee, paring, keha)

        except (ValueError, UnicodeDecodeError) as viga:
            status, andmed = 400, {"error": str(viga)}

        except sqlite3.Error:
            status, andmed = 503, {"error": "Andmebaas pole hetkel kättesaadav."}

        finally:
            kasitleja.salvesta()

    return status, andmed, kasitleja.uus_tunnus
