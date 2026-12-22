#!/usr/bin/env bash
# A separate demo copy of the app with a sample school, next to the real one.
# It shares the textbooks and search index but has its own database (data/demo/),
# so trying things out never touches the school's real data.
#
#   scripts/demo.sh           start the demo (filled with sample data the first time)
#   scripts/demo.sh --reset   throw the demo data away and start again
set -euo pipefail
source "$(dirname "$0")/common.sh"

PORT="${DEMO_PORT:-8001}"
DEMO=data/demo
find_uv || die "uv not found; run scripts/setup.sh first"
ensure_ollama
[ -f data/index/chunks.json ] || die "No search index yet; run scripts/setup.sh first"

if [ "${1:-}" = "--reset" ]; then
  rm -rf "$DEMO"
fi
mkdir -p "$DEMO"
for shared in index pages summaries; do
  [ -e "$DEMO/$shared" ] || ln -s "../$shared" "$DEMO/$shared"
done
fresh=0
[ -f "$DEMO/assistant.db" ] || fresh=1

DATA_DIR="$DEMO" TEACHER_PIN="" "$UV" run uvicorn studyassistant.app:create_app --factory \
  --host 0.0.0.0 --port "$PORT" > "$DEMO/server.log" 2>&1 &
server=$!
trap 'kill $server 2>/dev/null || true' EXIT
for _ in $(seq 1 60); do
  curl -sf "http://localhost:$PORT/api/health" > /dev/null && break
  sleep 1
done

if [ "$fresh" = 1 ]; then
  say "Filling the demo with a sample school…"
  "$UV" run python scripts/sample_data.py "http://localhost:$PORT" "$DEMO/demo-logins.txt" "$DEMO/assistant.db"
fi

say "Demo school is running:"
echo "    Students:  http://localhost:$PORT"
echo "    Staff:     http://localhost:$PORT/admin"
echo "    Sign-in details: $DEMO/demo-logins.txt"
wait $server
