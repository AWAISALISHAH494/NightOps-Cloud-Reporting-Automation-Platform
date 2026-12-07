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

START_TIME_MS=$(date +%s%3N)

get_duration() {
    local end_time_ms
    local duration_ms

    end_time_ms=$(date +%s%3N)
    duration_ms=$(( end_time_ms - START_TIME_MS ))

    printf '%d.%03d' \
        "$((duration_ms / 1000))" \
        "$((duration_ms % 1000))"
}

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

REPORT_DATE="$(date -d yesterday +%F)"

while (($#)); do
    case "$1" in
        --date)
            if [[ $# -lt 2 ]]; then
                echo "ERROR: --date requires YYYY-MM-DD"
                exit 2
            fi
            REPORT_DATE="$2"
            shift 2
            ;;
        *)
            echo "ERROR: Unsupported argument: $1"
            exit 2
            ;;
    esac
done

if ! VALIDATED_DATE="$(date -d "$REPORT_DATE" +%F 2>/dev/null)" ||
   [[ "$VALIDATED_DATE" != "$REPORT_DATE" ]]; then
    echo "ERROR: Invalid reporting date: $REPORT_DATE"
    exit 2
fi

echo "Reporting date: $REPORT_DATE"

exec 9>"$LOCK_FILE"

if ! flock -n 9; then
    echo "SKIPPED: Another NightOps job is already running"
    exit 0
fi

echo "Execution lock acquired"

echo "Creating PostgreSQL execution record..."

if ! EXECUTION_ID="$(
    "$PYTHON" -m app.database.cli start \
        --report-date "$REPORT_DATE"
)"; then
    echo "ERROR: Could not create database execution record"
    exit 1
fi

echo "Database execution ID: $EXECUTION_ID"

ATTEMPT=0
TRACKING_FINALIZED=0
LAST_ERROR=""

finalize_execution() {
    local status="$1"
    local attempts="$2"
    local duration="$3"
    local error_message="${4:-}"

    if "$PYTHON" -m app.database.cli finish \
        --execution-id "$EXECUTION_ID" \
        --status "$status" \
        --attempts "$attempts" \
        --duration "$duration" \
        --error "$error_message"; then

        TRACKING_FINALIZED=1
        return 0
    else
        echo "ERROR: Could not finalize database execution record"
        return 1
    fi
}

handle_exit() {
    local exit_code=$?
    trap - EXIT

    if [[ -n "${EXECUTION_ID:-}" ]] &&
       (( TRACKING_FINALIZED == 0 )); then

        local duration
        duration=$(get_duration)

        echo "WARNING: Unexpected exit; attempting database finalization"

        "$PYTHON" -m app.database.cli finish \
            --execution-id "$EXECUTION_ID" \
            --status FAILED \
            --attempts "$ATTEMPT" \
            --duration "$duration" \
            --error "Unexpected script exit, code: $exit_code" \
            || echo "CRITICAL: Database record could not be finalized"
    fi
}

trap handle_exit EXIT

echo "Running pre-execution health checks..."

if ! "$PROJECT_DIR/scripts/health_check.sh"; then
    echo "ERROR: Health checks failed"

    DURATION=$(get_duration)

    finalize_execution \
        FAILED 0 "$DURATION" \
        "Pre-execution health checks failed"

    exit 1
fi

SUCCESS=0

while (( ATTEMPT < MAX_ATTEMPTS )); do
    ATTEMPT=$(( ATTEMPT + 1 ))

    echo
    echo "Execution attempt: $ATTEMPT/$MAX_ATTEMPTS"

    if OUTPUT="$(
        "$PYTHON" -m app.main --date "$REPORT_DATE" 2>&1
    )"; then

        printf '%s\n' "$OUTPUT"

        SUCCESS=1
        echo "Reporting job completed successfully"
        break

    else
        APP_EXIT_CODE=$?
        printf '%s\n' "$OUTPUT"

        LAST_ERROR="$OUTPUT"

        echo "WARNING: Reporting attempt $ATTEMPT failed"
        echo "Application exit code: $APP_EXIT_CODE"

        # Exit code 2 means permanent data-validation failure.
        if (( APP_EXIT_CODE == 2 )); then
            echo "PERMANENT ERROR: Data validation failed."
            echo "Retry skipped because the input data must be corrected."

            DURATION=$(get_duration)

            finalize_execution \
                FAILED "$ATTEMPT" "$DURATION" "$LAST_ERROR"

            echo "Finished: $(date -Is)"
            exit 1
        fi

        if (( ATTEMPT < MAX_ATTEMPTS )); then
            DELAY=$(( RETRY_DELAY * (2 ** (ATTEMPT - 1)) ))
            echo "Retrying in $DELAY seconds..."
            sleep "$DELAY"
        fi
    fi
done

DURATION=$(get_duration)

if (( SUCCESS == 1 )); then
    echo "STATUS: SUCCESS"
    echo "Attempts: $ATTEMPT"
    echo "Duration: ${DURATION} seconds"

    finalize_execution \
        SUCCESS "$ATTEMPT" "$DURATION"

    echo "Finished: $(date -Is)"
    exit 0
else
    echo "STATUS: FAILED"
    echo "All $MAX_ATTEMPTS attempts exhausted"
    echo "Duration: ${DURATION} seconds"

    finalize_execution \
        FAILED "$ATTEMPT" "$DURATION" \
        "${LAST_ERROR:-Reporting failed after $ATTEMPT attempts}"

    echo "Finished: $(date -Is)"
    exit 1
fi
