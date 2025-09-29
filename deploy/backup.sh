#!/bin/bash
# Backup the PostgreSQL database to a SQL file.

set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: $0 <output-file.sql>"
  exit 1
fi

OUTPUT="$1"

# Ensure DATABASE_URL is set
if [ -z "${DATABASE_URL:-}" ]; then
  echo "DATABASE_URL environment variable is not set"
  exit 1
fi

echo "Dumping database to $OUTPUT..."
pg_dump "$DATABASE_URL" -f "$OUTPUT"
echo "Backup complete."