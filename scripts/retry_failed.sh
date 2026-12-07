
#!/usr/bin/env bash

set -Eeuo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [[ $# -ne 1 ]]; then
    echo "Usage: $0 YYYY-MM-DD"
    exit 2
fi

REPORT_DATE="$1"

if [[ ! "$REPORT_DATE" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]; then
    echo "ERROR: Date must use YYYY-MM-DD format"
    exit 2
fi

if ! date -d "$REPORT_DATE" >/dev/null 2>&1; then
    echo "ERROR: Invalid calendar date"
    exit 2
fi

echo "Starting manual retry for $REPORT_DATE"

exec "$PROJECT_DIR/scripts/run_nightly.sh" \
    --date "$REPORT_DATE"
