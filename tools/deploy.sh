#!/bin/bash
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
SIHT="${1:-$HOME/public_html}"

if [ ! -x "$REPO/.venv/bin/python3" ]; then
    python3 -m venv "$REPO/.venv"
fi

"$REPO/.venv/bin/pip" install --quiet -r "$REPO/requirements.txt"

mkdir -p "$SIHT" "$REPO/data"
cp -r "$REPO/public_html/." "$SIHT/"

API="$SIHT/cgi-bin/api.py"
sed -i "1s|.*|#!/usr/bin/python3|" "$API"
sed -i "s|^JUUR = .*|JUUR = Path(\"$REPO\")|" "$API"

chmod 755 "$SIHT" "$SIHT/cgi-bin" "$API"

VEEBIANDMED="/var/lib/web_data/$(id -un)"

if [ -d "$VEEBIANDMED" ]; then
    sed -i "s|^ANDMEKAUST = .*|ANDMEKAUST = \"$VEEBIANDMED\"|" "$API"

    if [ ! -f "$VEEBIANDMED/gridrush.sqlite3" ] && [ -f "$REPO/data/gridrush.sqlite3" ]; then
        cp "$REPO/data/gridrush.sqlite3" "$VEEBIANDMED/"
    fi
fi

cd "$REPO"
.venv/bin/python3 -c "from gridrush.statistics import loo_tabelid; loo_tabelid()"
.venv/bin/python3 -m tools.sync_prices status

if [ -O "$VEEBIANDMED/gridrush.sqlite3" ]; then
    chmod g+w "$VEEBIANDMED/gridrush.sqlite3"
fi

echo "Valmis: $SIHT"
