"""Gridrushi kohalik testserver, mis jäljendab ülikooli serveri CGI API-t."""

import json
import os

from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from gridrush.api import MAX_PIKKUS, kasitle, kupsis
from gridrush.statistics import loo_tabelid


ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT / "public_html")

API_TEE = "/cgi-bin/api.py"


class Handler(SimpleHTTPRequestHandler):

    def kasitle_api(self, meetod):
        url = urlsplit(self.path)

        if url.path != API_TEE and not url.path.startswith(API_TEE + "/"):
            return False

        keha = b""

        if meetod == "POST":
            try:
                pikkus = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                pikkus = 0

            if pikkus > 0:
                keha = self.rfile.read(min(pikkus, MAX_PIKKUS + 1))

        status, andmed, uus_tunnus = kasitle(
            meetod,
            url.path[len(API_TEE):],
            url.query,
            keha,
            self.headers.get("Cookie", "")
        )

        body = json.dumps(andmed, ensure_ascii=False).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))

        if uus_tunnus:
            self.send_header("Set-Cookie", kupsis(uus_tunnus, API_TEE))

        self.end_headers()
        self.wfile.write(body)

        return True

    def do_GET(self):
        if not self.kasitle_api("GET"):
            super().do_GET()

    def do_POST(self):
        if not self.kasitle_api("POST"):
            self.send_error(404)


if __name__ == "__main__":
    loo_tabelid()
    print(
        "Ava http://127.0.0.1:8000/index.html",
        flush=True
    )

    ThreadingHTTPServer(
        ("127.0.0.1", 8000),
        Handler
    ).serve_forever()
