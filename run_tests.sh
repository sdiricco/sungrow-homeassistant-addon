#!/bin/bash
# Test dell'add-on Sungrow.
#   ./run_tests.sh          → test offline
#   ./run_tests.sh --live   → anche prova dal vivo contro iSolarCloud (serve il file .env)
set -euo pipefail
cd "$(dirname "$0")"

PYTHON="python3"
[ -x venv/bin/python ] && PYTHON="venv/bin/python"

echo "🧪 Test offline"
"$PYTHON" -m unittest discover -s tests -t . -v

if [ "${1:-}" = "--live" ]; then
    if [ ! -f .env ]; then
        echo "❌ File .env mancante: copia config.example.yaml e crea .env con APP_KEY, API_ACCESS_KEY, USER_ACCOUNT, USER_PASSWORD"
        exit 1
    fi
    set -a; source .env; set +a
    echo -e "\n🌐 Prova dal vivo iSolarCloud"
    "$PYTHON" -m tests.live_check
fi
