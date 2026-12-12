#!/bin/bash
# Compatibility entry point; the portable Compose backup is the single implementation.
set -euo pipefail
SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
exec python3 "$SCRIPT_DIR/backup.py" "${1:-$HOME/schoolbrug-backups}"
