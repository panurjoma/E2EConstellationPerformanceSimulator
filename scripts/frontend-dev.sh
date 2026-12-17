#!/usr/bin/env bash
# Start the demo frontend against a locally running E2EPS API (for example the
# "Debug: E2EPS API (FastAPI, port 8020)" VS Code launch config).
# Ports: E2EPS_API_PORT (default 8020) and FRONTEND_PORT (default 5180). The API's
# CORS allows only port 5180, so change FRONTEND_PORT only together with the API.
# Installs the optional scenario assistant SDK into the repo .venv when it is missing.
set -euo pipefail

API_PORT="${E2EPS_API_PORT:-8020}"
FRONTEND_PORT="${FRONTEND_PORT:-5180}"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

port_in_use() {
    ss -ltnH "sport = :$1" | grep -q .
}

if port_in_use "$FRONTEND_PORT"; then
    echo "Port $FRONTEND_PORT is already in use; stop that process first." >&2
    exit 1
fi
if [ ! -x "$REPO_ROOT/.venv/bin/python" ] || ! "$REPO_ROOT/.venv/bin/python" -c "import copilot" 2>/dev/null; then
    echo "Installing the optional scenario assistant SDK (make e2eps-install-assistant)..."
    make -C "$REPO_ROOT" e2eps-install-assistant
    echo "Restart the API debug session so it picks up the SDK." >&2
fi
if ! port_in_use "$API_PORT"; then
    echo "Warning: no API is listening on port $API_PORT yet; start the debug launch config." >&2
fi

cd "$REPO_ROOT/frontend"
if [ ! -d node_modules ]; then
    npm ci
fi
echo "Frontend on http://127.0.0.1:$FRONTEND_PORT, API at http://127.0.0.1:$API_PORT"
VITE_E2EPS_API_URL="http://127.0.0.1:$API_PORT" exec npx vite --port "$FRONTEND_PORT" --strictPort
