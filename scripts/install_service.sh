#!/usr/bin/env bash
# Start the study assistant by itself when the lab PC turns on, and again after a crash.
# Uses systemd; asks for the computer's administrator password.
#
#   scripts/install_service.sh             install and start
#   scripts/install_service.sh --print     only show what would be installed
#   scripts/install_service.sh --remove    stop starting by itself (keeps all data)
#
# Settings such as PORT or TEACHER_PIN go in data/service.env, one NAME=value per line.
set -euo pipefail
source "$(dirname "$0")/common.sh"

APP=study-assistant
AI=study-assistant-ollama
UNITS=/etc/systemd/system
unit_path="${ROOT//%/%%}"  # systemd reads % as a special character

# Ollama's own installer adds a service. Without it (the no-sudo install) we add one.
needs_ai_unit() { [ -f "$UNITS/$AI.service" ] || ! systemctl cat ollama.service >/dev/null 2>&1; }

ai_unit() {
  local bin
  bin="$(command -v "$OLLAMA")"
  cat <<UNIT
[Unit]
Description=Ollama for the Offline Study Assistant
StartLimitIntervalSec=0

[Service]
User=$(id -un)
ExecStart="${bin//%/%%}" serve
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
UNIT
}

app_unit() {
  local ai=ollama.service
  if needs_ai_unit; then ai="$AI.service"; fi
  cat <<UNIT
[Unit]
Description=Offline Study Assistant
Wants=$ai
After=network.target $ai
StartLimitIntervalSec=0

[Service]
User=$(id -un)
WorkingDirectory=$unit_path
Environment=UV_OFFLINE=1 OLLAMA_MANAGED=1
EnvironmentFile=-$unit_path/data/service.env
ExecStart="$unit_path/scripts/start.sh"
Restart=always
RestartSec=5
TimeoutStopSec=15

[Install]
WantedBy=multi-user.target
UNIT
}

[ "$(id -u)" -ne 0 ] || die "Run this without sudo, as the user who owns this folder. It asks for the password itself."
command -v systemctl >/dev/null 2>&1 || die "This computer does not use systemd. Start the app with scripts/start.sh instead."

case "${1:-}" in
  --print)
    find_ollama || die "Ollama is not installed. See README → Setup (step 1)."
    if needs_ai_unit; then echo "# $UNITS/$AI.service"; ai_unit; echo; fi
    echo "# $UNITS/$APP.service"; app_unit
    ;;
  --remove)
    for unit in "$APP" "$AI"; do
      if [ -f "$UNITS/$unit.service" ]; then
        sudo systemctl disable --now "$unit.service"
        sudo rm "${UNITS:?}/${unit:?}.service"
      fi
    done
    sudo systemctl daemon-reload
    say "Removed. Start the app by hand with scripts/start.sh"
    ;;
  "")
    find_uv || die "uv not found; run scripts/setup.sh first"
    find_ollama || die "Ollama is not installed. See README → Setup (step 1)."
    [ -f data/index/chunks.json ] || die "No search index yet; run scripts/setup.sh first"
    PORT=8000
    if [ -f data/service.env ]; then
      PORT="$(sed -n 's/^PORT=//p' data/service.env | tail -1)"
      PORT="${PORT:-8000}"
    fi
    if ! systemctl is-active --quiet "$APP" && curl -s -o /dev/null "http://localhost:$PORT"; then
      die "Something is already running on port $PORT. Stop it first (Ctrl+C where scripts/start.sh is running)."
    fi
    units=("$APP.service")
    app="$(app_unit)"
    if needs_ai_unit; then
      ai_unit | sudo tee "$UNITS/$AI.service" >/dev/null
      units=("$AI.service" "$APP.service")
    fi
    printf '%s\n' "$app" | sudo tee "$UNITS/$APP.service" >/dev/null
    sudo systemctl daemon-reload
    sudo systemctl enable "${units[@]}"
    sudo systemctl restart "$APP.service"
    for _ in $(seq 60); do
      if curl -sf "http://localhost:$PORT/api/health" >/dev/null; then
        say "Installed. The app starts with the computer: http://localhost:$PORT"
        echo "    Status:  systemctl status $APP"
        echo "    Log:     journalctl -u $APP -e"
        exit 0
      fi
      sleep 1
    done
    die "The app did not answer in a minute. Look at: journalctl -u $APP -e"
    ;;
  *) die "Unknown option: $1 (use --print or --remove)" ;;
esac
