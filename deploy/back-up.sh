#!/bin/bash
# Dagelijkse back-up van SchoolBrug (SQLite of PostgreSQL).
# Gebruik: ./back-up.sh [doelmap]   (default: ~/schoolbrug-backups)
# Zet in cron:  0 3 * * *  /pad/SchoolBrug/deploy/back-up.sh

set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
PROJECT_DIR=$(dirname "$SCRIPT_DIR")
DOEL=${1:-$HOME/schoolbrug-backups}
DATUM=$(date +%Y%m%d-%H%M)
mkdir -p "$DOEL"

if [ "${DB_ENGINE:-sqlite}" = "postgres" ]; then
    echo "PostgreSQL-backup via pg_dump..."
    pg_dump -h "${DB_HOST:-db}" -U "${DB_USER:-schoolbrug}" "${DB_NAME:-schoolbrug}" | gzip > "$DOEL/schoolbrug-$DATUM.sql.gz"
else
    echo "SQLite-backup..."
    "$PROJECT_DIR/../.venv/bin/python" "$PROJECT_DIR/manage.py" dumpdata \
        --exclude auth.permission --exclude contenttypes --exclude sessions \
        --exclude admin.logentry > "$DOEL/schoolbrug-$DATUM.json"
fi

# Media-bestanden (indien aanwezig) meenemen
if [ -d "$PROJECT_DIR/media" ]; then
    tar -czf "$DOEL/media-$DATUM.tar.gz" -C "$PROJECT_DIR" media
fi

# Bewaar alleen de laatste 30 back-ups
ls -1t "$DOEL"/schoolbrug-* "$DOEL"/media-* 2>/dev/null | tail -n +31 | xargs -r rm -f

echo "Back-up klaar: $DOEL"
