#!/usr/bin/env bash
# Lokální testy generátoru faktur: wrangler dev + e2e v prohlížeči (Playwright) + kontrola obsahu PDF (pypdf).
# Požadavky: Node 18+, Python 3 s playwright a pypdf. V prostředí s proxy: NO_PROXY=127.0.0.1,localhost.
set -euo pipefail
cd "$(dirname "$0")/.."
export NO_PROXY="${NO_PROXY:-127.0.0.1,localhost}" no_proxy="${no_proxy:-127.0.0.1,localhost}" WRANGLER_SEND_METRICS=false
cleanup(){ kill ${WPID:-0} 2>/dev/null || true; pkill -f "wrangler dev --local --port 8790" 2>/dev/null || true; }
trap cleanup EXIT
npx wrangler dev --local --port 8790 --ip 127.0.0.1 > /tmp/faktury-wrangler.log 2>&1 & WPID=$!
for i in $(seq 1 60); do curl -s -o /dev/null http://127.0.0.1:8790/robots.txt && break; sleep 1; done
python3 tests/e2e.py
