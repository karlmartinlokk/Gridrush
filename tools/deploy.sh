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
sed -i "1s|.*|#!$REPO/.venv/bin/python3|" "$API"
sed -i "s|^JUUR = .*|JUUR = Path(\"$REPO\")|" "$API"

chmod 755 "$SIHT" "$SIHT/cgi-bin" "$API"

cd "$REPO"
.venv/bin/python3 -c "from gridrush.statistics import loo_tabelid; loo_tabelid()"
.venv/bin/python3 -m tools.sync_prices status

if command -v getenforce >/dev/null && [ "$(getenforce)" = "Enforcing" ]; then
    chmod o+x "$HOME"
    chmod -R o+rX "$REPO" "$SIHT"
    chcon -R -t httpd_user_content_t "$REPO"
    chcon -R -t httpd_user_script_exec_t "$REPO/.venv/bin"
    chcon -t httpd_user_script_exec_t "$API"
fi

echo "Valmis: $SIHT"
