#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REQUIREMENTS_FILE="$ROOT_DIR/requirements.txt"
VENV_DIR="$ROOT_DIR/venv"
STAGE="startup"

report_unexpected_failure() {
    local status=$?
    printf '[build.sh] ERROR during %s (exit %d).\n' "$STAGE" "$status" >&2
    exit "$status"
}

fail() {
    printf '[build.sh] ERROR: %s\n' "$*" >&2
    exit 1
}

trap report_unexpected_failure ERR
cd "$ROOT_DIR"

[[ -f "$REQUIREMENTS_FILE" ]] || fail "dependency file not found: $REQUIREMENTS_FILE"

STAGE="selecting Python environment"
if [[ -n "${VIRTUAL_ENV:-}" && -f "$VIRTUAL_ENV/bin/activate" && -x "$VIRTUAL_ENV/bin/python" ]]; then
    VENV_DIR="$VIRTUAL_ENV"
    printf '[build.sh] Using active virtual environment: %s\n' "$VENV_DIR"
elif [[ -f "$ROOT_DIR/venv/bin/activate" && -x "$ROOT_DIR/venv/bin/python" ]]; then
    printf '[build.sh] Using project virtual environment: %s\n' "$VENV_DIR"
elif [[ -f "$ROOT_DIR/.venv/bin/activate" && -x "$ROOT_DIR/.venv/bin/python" ]]; then
    VENV_DIR="$ROOT_DIR/.venv"
    printf '[build.sh] Using project virtual environment: %s\n' "$VENV_DIR"
else
    [[ ! -e "$VENV_DIR" ]] || fail "found an unusable virtual environment at $VENV_DIR; repair or remove it, then rerun"

    BOOTSTRAP_PYTHON=""
    if [[ -n "${BUILD_PYTHON:-}" ]]; then
        BOOTSTRAP_PYTHON="$BUILD_PYTHON"
    elif command -v python3 >/dev/null 2>&1; then
        BOOTSTRAP_PYTHON="$(command -v python3)"
    elif command -v python >/dev/null 2>&1; then
        BOOTSTRAP_PYTHON="$(command -v python)"
    fi
    [[ -n "$BOOTSTRAP_PYTHON" ]] || fail "no Python 3 interpreter found; install Python 3 or set BUILD_PYTHON"

    STAGE="creating virtual environment"
    printf '[build.sh] Creating virtual environment with %s at %s\n' "$BOOTSTRAP_PYTHON" "$VENV_DIR"
    "$BOOTSTRAP_PYTHON" -m venv "$VENV_DIR" \
        || fail "could not create virtual environment at $VENV_DIR"
fi

STAGE="activating virtual environment"
source "$VENV_DIR/bin/activate" \
    || fail "could not activate virtual environment at $VENV_DIR"
PYTHON="$VENV_DIR/bin/python"
[[ -x "$PYTHON" ]] || fail "virtual-environment Python is not executable: $PYTHON"

STAGE="installing Python dependencies"
printf '[build.sh] Installing dependencies from %s\n' "$REQUIREMENTS_FILE"
"$PYTHON" -m pip install --disable-pip-version-check --no-input -r "$REQUIREMENTS_FILE" \
    || fail "dependency installation failed; check the pip output and network/package access"

STAGE="building ROM"
printf '[build.sh] Building ROM\n'
"$PYTHON" build.py "$@" \
    || fail "ROM build failed"

STAGE="validating ROM"
printf '[build.sh] Validating ROM\n'
"$PYTHON" tests/validate_current.py \
    || fail "ROM validation failed"

printf '[build.sh] Build and validation completed successfully.\n'
