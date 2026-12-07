
#!/usr/bin/env bash

set -Eeuo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

PYTHON="$PROJECT_DIR/.venv/bin/python"
INPUT_FILE="${INPUT_FILE:-$PROJECT_DIR/data/input/transactions.csv}"
REPORT_DIR="${REPORT_DIR:-$PROJECT_DIR/reports/daily}"
LOG_DIR="${LOG_DIR:-$PROJECT_DIR/logs}"

MIN_DISK_FREE_PERCENT="${MIN_DISK_FREE_PERCENT:-10}"

echo "Starting NightOps health check..."


if [[ ! -x "$PYTHON" ]]; then
    echo "FAIL: Python virtual environment missing"
    exit 1
fi

echo "PASS: Python executable available"

if [[ ! -f "$INPUT_FILE" || ! -r "$INPUT_FILE" ]]; then
    echo "FAIL: Input CSV missing or unreadable: $INPUT_FILE"
    exit 1
fi

echo "PASS: Input CSV available"

for directory in "$REPORT_DIR" "$LOG_DIR"; do
    mkdir -p "$directory"

    if [[ ! -w "$directory" ]]; then
        echo "FAIL: Directory not writable: $directory"
        exit 1
    fi
done

echo "PASS: Required directories writable"


for command in flock df find; do
    if ! command -v "$command" >/dev/null 2>&1; then
        echo "FAIL: Required command unavailable: $command"
        exit 1
    fi
done

echo "PASS: Required system commands available"

AVAILABLE_PERCENT=$(
    df -P "$PROJECT_DIR" |
    awk 'NR == 2 {gsub("%", "", $5); print 100 - $5}'
)

if (( AVAILABLE_PERCENT < MIN_DISK_FREE_PERCENT )); then
    echo "FAIL: Insufficient disk space"
    echo "Available: ${AVAILABLE_PERCENT}%"
    exit 1
fi

echo "PASS: Disk space available: ${AVAILABLE_PERCENT}%"


"$PYTHON" -c "import app.main"

echo "PASS: Python application imports successfully"

echo "NightOps health check completed successfully"
