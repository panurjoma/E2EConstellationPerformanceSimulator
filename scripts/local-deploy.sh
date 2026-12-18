#!/usr/bin/env bash
# Local deployment of the E2EPS demo as two local processes (ADR-E2EPS-048), Linux (bash 4.3 or later).
#
# 1. Installs everything inside the repository, never in shared environments:
#    - the Python 3.11 virtual environment .venv with the locked dependencies (Poetry), including the
#      optional scenario assistant SDK;
#    - Poetry itself in .tools/poetry when it is not on PATH;
#    - the locked npm packages in frontend/node_modules.
# 2. Starts the API (uvicorn, http://127.0.0.1:8000) and the frontend (Vite, http://127.0.0.1:5180) from
#    those environments, and stops both on Ctrl+C.
#
# Needs Python 3.11 and Node 20 or later. The Windows version is scripts/local-deploy.ps1.
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV="$REPO_ROOT/.venv"
POETRY_HOME_VENV="$REPO_ROOT/.tools/poetry"
POETRY_VERSION="1.8.5"
FRONTEND="$REPO_ROOT/frontend"
API_HOST="127.0.0.1"
API_PORT="${E2EPS_API_PORT:-8000}"
# The API's CORS allows only this frontend port (ADR-E2EPS-035).
FRONTEND_PORT="5180"

INSTALL=1
RUN=1
ASSISTANT=1
SMOKE=0

usage() {
    cat <<EOF
Usage: scripts/local-deploy.sh [options]

Installs the E2EPS demo locally (.venv, frontend/node_modules) and runs the API and the frontend.

Options:
  --install-only   install, do not start the processes
  --skip-install   start with the environments already installed
  --no-assistant   skip the optional Copilot SDK of the scenario assistant
  --smoke-test     start both processes, check they answer, then stop them
  -h, --help       show this help

Environment:
  PYTHON           Python 3.11 interpreter used to create .venv (default: python3.11, then python3)
  E2EPS_API_PORT   API port (default 8000)
EOF
}

while [ $# -gt 0 ]; do
    case "$1" in
        --install-only) RUN=0 ;;
        --skip-install) INSTALL=0 ;;
        --no-assistant) ASSISTANT=0 ;;
        --smoke-test) SMOKE=1 ;;
        -h | --help) usage; exit 0 ;;
        *) echo "Unknown option: $1" >&2; usage >&2; exit 2 ;;
    esac
    shift
done

log() { echo "[local-deploy] $*"; }
fail() { echo "[local-deploy] error: $*" >&2; exit 1; }

is_python_311() {
    command -v "$1" >/dev/null 2>&1 && "$1" -c 'import sys; sys.exit(sys.version_info[:2] != (3, 11))' 2>/dev/null
}

find_python() {
    local candidate
    for candidate in "${PYTHON:-}" python3.11 python3 python; do
        if [ -n "$candidate" ] && is_python_311 "$candidate"; then
            echo "$candidate"
            return
        fi
    done
    fail "Python 3.11 not found; install it or set PYTHON to its path"
}

check_node() {
    command -v node >/dev/null 2>&1 || fail "Node.js not found; install Node 20 or later"
    command -v npm >/dev/null 2>&1 || fail "npm not found; install Node 20 or later"
    local major
    major="$(node -p 'process.versions.node.split(".")[0]')"
    [ "$major" -ge 20 ] || fail "Node $major found; Node 20 or later is needed"
}

find_poetry() {
    if command -v poetry >/dev/null 2>&1; then
        echo poetry
        return
    fi
    if [ ! -x "$POETRY_HOME_VENV/bin/poetry" ]; then
        log "Poetry not on PATH; installing Poetry $POETRY_VERSION in .tools/poetry" >&2
        "$1" -m venv "$POETRY_HOME_VENV"
        "$POETRY_HOME_VENV/bin/python" -m pip install --quiet --upgrade pip >&2
        "$POETRY_HOME_VENV/bin/python" -m pip install --quiet "poetry==$POETRY_VERSION" >&2
    fi
    echo "$POETRY_HOME_VENV/bin/poetry"
}

install_python() {
    local python poetry
    python="$(find_python)"
    if [ ! -x "$VENV/bin/python" ]; then
        log "Creating .venv with $python"
        "$python" -m venv "$VENV"
    fi
    poetry="$(find_poetry "$python")"
    local groups=()
    if [ "$ASSISTANT" -eq 1 ]; then
        groups=(--with assistant)
    fi
    log "Installing the locked Python dependencies in .venv"
    (cd "$REPO_ROOT" && VIRTUAL_ENV="$VENV" PATH="$VENV/bin:$PATH" "$poetry" install --no-interaction "${groups[@]}")
}

install_frontend() {
    check_node
    if [ -f "$FRONTEND/node_modules/.package-lock.json" ] && [ "$FRONTEND/node_modules/.package-lock.json" -nt "$FRONTEND/package-lock.json" ]; then
        log "frontend/node_modules is up to date"
        return
    fi
    log "Installing the locked npm packages in frontend/node_modules"
    (cd "$FRONTEND" && npm ci --no-audit --no-fund)
}

port_free() {
    "$VENV/bin/python" -c 'import socket, sys; socket.create_server(("127.0.0.1", int(sys.argv[1]))).close()' "$1" 2>/dev/null
}

wait_http() {
    "$VENV/bin/python" - "$1" <<'EOF'
import sys
import time
import urllib.request

url = sys.argv[1]
deadline = time.monotonic() + 120
while time.monotonic() < deadline:
    try:
        with urllib.request.urlopen(url, timeout=2) as response:
            if response.status == 200:
                sys.exit(0)
    except OSError:
        pass
    time.sleep(1)
sys.exit(1)
EOF
}

PIDS=()
stop_all() {
    local pid
    for pid in "${PIDS[@]}"; do
        kill "$pid" 2>/dev/null || true
    done
    for pid in "${PIDS[@]}"; do
        wait "$pid" 2>/dev/null || true
    done
}

run() {
    [ -x "$VENV/bin/python" ] || fail ".venv not found; run without --skip-install first"
    [ -f "$FRONTEND/node_modules/vite/bin/vite.js" ] || fail "frontend/node_modules not found; run without --skip-install first"
    check_node
    port_free "$API_PORT" || fail "port $API_PORT is in use; stop that process or set E2EPS_API_PORT"
    port_free "$FRONTEND_PORT" || fail "port $FRONTEND_PORT is in use; stop that process first"

    trap stop_all EXIT
    trap 'exit 130' INT TERM

    log "Starting the API on http://$API_HOST:$API_PORT"
    (cd "$REPO_ROOT" && exec "$VENV/bin/python" -m uvicorn e2eps.api.app:create_app --factory \
        --host "$API_HOST" --port "$API_PORT") &
    PIDS+=("$!")

    log "Starting the frontend on http://127.0.0.1:$FRONTEND_PORT"
    (cd "$FRONTEND" && VITE_E2EPS_API_URL="http://$API_HOST:$API_PORT" exec node node_modules/vite/bin/vite.js \
        --port "$FRONTEND_PORT" --strictPort) &
    PIDS+=("$!")

    wait_http "http://$API_HOST:$API_PORT/health" || fail "the API did not answer on port $API_PORT"
    wait_http "http://127.0.0.1:$FRONTEND_PORT/" || fail "the frontend did not answer on port $FRONTEND_PORT"

    if [ "$SMOKE" -eq 1 ]; then
        log "Smoke test passed: API and frontend answer"
        return
    fi
    log "Ready: open http://127.0.0.1:$FRONTEND_PORT (API docs at http://$API_HOST:$API_PORT/docs). Ctrl+C stops both."
    wait -n "${PIDS[@]}" || true
    fail "a process stopped; stopping the other one"
}

if [ "$INSTALL" -eq 1 ]; then
    install_python
    install_frontend
fi
if [ "$RUN" -eq 1 ]; then
    run
fi
