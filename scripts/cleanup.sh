#!/usr/bin/env bash

set -Eeuo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

REPORT_DIR="$PROJECT_DIR/reports/daily"
LOG_DIR="$PROJECT_DIR/logs"

REPORT_RETENTION_DAYS="${REPORT_RETENTION_DAYS:-90}"
LOG_RETENTION_DAYS="${LOG_RETENTION_DAYS:-30}"

DRY_RUN="${DRY_RUN:-1}"

# Validate configuration
for value in "$REPORT_RETENTION_DAYS" "$LOG_RETENTION_DAYS"; do
    if ! [[ "$value" =~ ^[1-9][0-9]*$ ]]; then
        echo "ERROR: Retention must be a positive integer"
        exit 2
    fi
done

if [[ "$DRY_RUN" != "0" && "$DRY_RUN" != "1" ]]; then
    echo "ERROR: DRY_RUN must be 0 or 1"
    exit 2
fi

echo "=========================================="
echo "NightOps Cleanup"
echo "Started: $(date -Is)"
echo "Dry run: $DRY_RUN"
echo "=========================================="

# Cleanup old report directories
if [[ -d "$REPORT_DIR" ]]; then

    echo "Checking old report directories..."

    find "$REPORT_DIR" \
        -mindepth 1 \
        -maxdepth 1 \
        -type d \
        -mtime +"$REPORT_RETENTION_DAYS" \
        -print \
        -exec bash -c '
            if [[ "$1" == "0" ]]; then
                rm -rf -- "$2"
                echo "DELETED: $2"
            else
                echo "DRY RUN: Would delete $2"
            fi
        ' _ "$DRY_RUN" {} \;

fi

# Cleanup old log files
if [[ -d "$LOG_DIR" ]]; then

    echo "Checking old log files..."

    find "$LOG_DIR" \
        -maxdepth 1 \
        -type f \
        -name "*.log" \
        -mtime +"$LOG_RETENTION_DAYS" \
        -print \
        -exec bash -c '
            if [[ "$1" == "0" ]]; then
                rm -f -- "$2"
                echo "DELETED: $2"
            else
                echo "DRY RUN: Would delete $2"
            fi
        ' _ "$DRY_RUN" {} \;

fi

echo "=========================================="
echo "Cleanup completed"
echo "Finished: $(date -Is)"
echo "=========================================="