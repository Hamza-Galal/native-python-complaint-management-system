#!/usr/bin/env bash
# ============================================================
#  Complaint Manager — one-command setup & launcher
#  Usage:  bash run.sh
#
#  1. verifies system prerequisites (python3, tkinter, curl,
#     venv support) and prints the apt command if one is missing
#  2. creates .venv on first run and installs gui/requirements.txt
#     inside it (reused afterwards; reinstalled only when the
#     requirements file changes — never into system Python)
#  3. starts the backend with the venv's Python — or reuses one
#     that is already healthy on :8880 — and waits for a real
#     HTTP 200 from /api/health
#  4. runs the GUI in the foreground with the venv's Python
#  5. on exit / Ctrl+C, stops ONLY a backend this script started
# ============================================================
set -euo pipefail

# ---- resolve the repository root from the script location ----
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"
ROOT="$SCRIPT_DIR"

HEALTH_PORT=8880
HEALTH_URL="http://localhost:${HEALTH_PORT}/api/health"
REQUIREMENTS="$ROOT/gui/requirements.txt"
VENV_DIR="$ROOT/.venv"
VENV_PY="$VENV_DIR/bin/python"
BACKEND_LOG="${TMPDIR:-/tmp}/complaint-manager-backend.log"
STARTUP_TIMEOUT=30            # seconds to wait for HTTP 200
BACKEND_PID=""                # set only when WE start the backend
STARTED_BACKEND=0

info() { printf '%s\n' "$*"; }
fail() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

info "== Complaint Manager =="

# ---- 1) system prerequisites (never run sudo ourselves) ----
command -v python3 >/dev/null 2>&1 || fail "python3 is not installed.
Install the prerequisites once with:
    sudo apt update && sudo apt install python3 python3-tk python3-venv curl"

python3 -c 'import tkinter' >/dev/null 2>&1 || fail "tkinter is missing (the GUI needs it).
Install it once with:
    sudo apt install python3-tk"

command -v curl >/dev/null 2>&1 || fail "curl is not installed (needed for the backend health check).
Install it once with:
    sudo apt install curl"

python3 -c 'import ensurepip' >/dev/null 2>&1 || fail "Python venv support is missing.
Install it once with:
    sudo apt install python3-venv"

[ -f "$REQUIREMENTS" ] || fail "gui/requirements.txt not found in $ROOT.
Make sure you run this script from a complete checkout of the repository."

# ---- 2) virtual environment + GUI dependencies ----
info "[1/3] Checking the virtual environment..."
if [ ! -x "$VENV_PY" ]; then
    if [ -e "$VENV_DIR" ]; then
        info "      .venv exists but is broken — recreating it."
        rm -rf "$VENV_DIR"
    fi
    info "      Creating .venv (first run)..."
    python3 -m venv "$VENV_DIR" || fail "could not create the virtual environment at $VENV_DIR.
Check that python3-venv is installed:  sudo apt install python3-venv"
fi

"$VENV_PY" -c 'import tkinter' >/dev/null 2>&1 || fail "the virtual environment cannot import tkinter.
Install it once with:  sudo apt install python3-tk"

REQ_SHA="$(sha256sum "$REQUIREMENTS" | awk '{print $1}')"
REQ_STAMP="$VENV_DIR/.requirements.sha256"
if [ ! -f "$REQ_STAMP" ] || [ "$(cat "$REQ_STAMP")" != "$REQ_SHA" ]; then
    info "      Installing GUI dependencies from gui/requirements.txt ..."
    "$VENV_PY" -m pip install -r "$REQUIREMENTS" || fail "dependency installation failed (see the pip output above).
Check your internet connection, then re-run:  bash run.sh
For a clean retry you can delete the environment first:  rm -rf .venv"
    printf '%s\n' "$REQ_SHA" > "$REQ_STAMP"
    info "      Dependencies installed into .venv."
else
    info "      Dependencies up to date — reusing .venv."
fi

# ---- 3) backend: reuse if healthy, otherwise start and wait ----
health_code() {
    # HTTP status of the health endpoint, or "000" if unreachable.
    local code
    code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 2 \
        "$HEALTH_URL" 2>/dev/null || true)"
    case "$code" in
        ''|*[!0-9]*) code="000" ;;
    esac
    printf '%s' "$code"
}

info "[2/3] Checking the backend on http://localhost:${HEALTH_PORT} ..."
CODE="$(health_code)"
if [ "$CODE" = "200" ]; then
    info "      Backend already running and healthy — reusing it"
    info "      (it was NOT started by this script and will NOT be stopped on exit)."
elif [ "$CODE" != "000" ]; then
    fail "something answers on port ${HEALTH_PORT} but ${HEALTH_URL} returned HTTP ${CODE} instead of 200.
Stop whatever is using that port, then re-run:  bash run.sh"
else
    info "      Starting the backend with the virtual environment Python..."
    "$VENV_PY" src/main.py >"$BACKEND_LOG" 2>&1 &
    BACKEND_PID=$!
    STARTED_BACKEND=1

    # Wait for a real HTTP 200 (not merely a TCP connection).
    ELAPSED=0
    while [ "$ELAPSED" -lt "$STARTUP_TIMEOUT" ]; do
        [ "$(health_code)" = "200" ] && break
        kill -0 "$BACKEND_PID" 2>/dev/null || break   # process died early
        sleep 1
        ELAPSED=$((ELAPSED + 1))
    done

    if [ "$(health_code)" != "200" ]; then
        {
            printf 'ERROR: backend did not return HTTP 200 within %ss.\n' \
                "$STARTUP_TIMEOUT"
            kill -0 "$BACKEND_PID" 2>/dev/null \
                || printf '       The backend process exited early.\n'
            printf '       Last lines of %s:\n' "$BACKEND_LOG"
            tail -n 30 "$BACKEND_LOG" 2>/dev/null || true
        } >&2
        exit 1    # the EXIT trap below stops the half-started process
    fi
    info "      Backend healthy (pid $BACKEND_PID)."
fi

# ---- cleanup: stop only a backend THIS script started ----
cleanup() {
    if [ "$STARTED_BACKEND" = "1" ] && [ -n "$BACKEND_PID" ]; then
        if kill -0 "$BACKEND_PID" 2>/dev/null; then
            info "Stopping the backend started by this script (pid $BACKEND_PID)..."
            kill "$BACKEND_PID" 2>/dev/null || true
            for _ in 1 2 3 4 5; do
                kill -0 "$BACKEND_PID" 2>/dev/null || break
                sleep 1
            done
            kill -9 "$BACKEND_PID" 2>/dev/null || true
        fi
        if kill -0 "$BACKEND_PID" 2>/dev/null; then
            printf 'WARNING: backend pid %s could not be stopped.\n' \
                "$BACKEND_PID" >&2
        else
            info "Backend stopped."
        fi
    fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

# ---- 4) GUI (foreground, venv Python) ----
info "[3/3] Starting the GUI (close the window or press Ctrl+C to exit)..."
GUI_RC=0
"$VENV_PY" gui/main.py || GUI_RC=$?
if [ "$GUI_RC" -ne 0 ]; then
    printf 'ERROR: the GUI exited with code %s (see the message above).\n' \
        "$GUI_RC" >&2
    exit "$GUI_RC"
fi
info "GUI closed."
