
#!/usr/bin/env bash

set -Eeuo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$PROJECT_DIR"

PYTHON="$PROJECT_DIR/.venv/bin/python"
LOG_DIR="$PROJECT_DIR/logs"

MAX_ATTEMPTS="${MAX_ATTEMPTS:-3}"
RETRY_DELAY="${RETRY_DELAY:-10}"

mkdir -p "$LOG_DIR"

LOG_FILE="$LOG_DIR/nightly-run.log"
LOCK_FILE="$PROJECT_DIR/logs/nightops.lock"

exec >> "$LOG_FILE" 2>&1

echo
echo "=========================================="
echo "NightOps Nightly Reporting"
echo "Started: $(date -Is)"
echo "=========================================="

START_TIME=$(date +%s)


if ! [[ "$MAX_ATTEMPTS" =~ ^[1-9][0-9]*$ ]]; then
    echo "ERROR: MAX_ATTEMPTS must be a positive integer"
    exit 2
fi

if ! [[ "$RETRY_DELAY" =~ ^[0-9]+$ ]]; then
    echo "ERROR: RETRY_DELAY must be a non-negative integer"
    exit 2
fi

if [[ ! -x "$PYTHON" ]]; then
    echo "ERROR: Python virtual environment unavailable"
    exit 1
fi


exec 9>"$LOCK_FILE"

if ! flock -n 9; then
    echo "SKIPPED: Another NightOps job is already running"
    exit 0
fi

echo "Execution lock acquired"

echo "Running pre-execution health checks..."

if ! "$PROJECT_DIR/scripts/health_check.sh"; then
    echo "ERROR: Health checks failed"
    exit 1
fi


ATTEMPT=1
SUCCESS=0

while (( ATTEMPT <= MAX_ATTEMPTS )); do

    echo
    echo "Execution attempt: $ATTEMPT/$MAX_ATTEMPTS"

    if "$PYTHON" -m app.main "$@"; then
        SUCCESS=1
        echo "Reporting job completed successfully"
        break
    fi

    echo "WARNING: Reporting attempt $ATTEMPT failed"

    if (( ATTEMPT < MAX_ATTEMPTS )); then
        DELAY=$(( RETRY_DELAY * (2 ** (ATTEMPT - 1)) ))

        echo "Retrying in $DELAY seconds..."
        sleep "$DELAY"
    fi

    ATTEMPT=$(( ATTEMPT + 1 ))
done

END_TIME=$(date +%s)
DURATION=$(( END_TIME - START_TIME ))

if (( SUCCESS == 1 )); then
    echo "STATUS: SUCCESS"
    echo "Duration: ${DURATION} seconds"
    echo "Finished: $(date -Is)"
    exit 0
else
    echo "STATUS: FAILED"
    echo "All $MAX_ATTEMPTS attempts exhausted"
    echo "Duration: ${DURATION} seconds"
    echo "Finished: $(date -Is)"
    exit 1
fi
