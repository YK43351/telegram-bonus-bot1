#!/bin/bash
# Start the bonus bot and landing page locally for development.

set -euo pipefail

# Load environment variables from .env if present
if [ -f .env ]; then
  export $(grep -v '^#' .env | xargs -d '\n')
fi

# Run database migrations
echo "Running migrations..."
alembic upgrade head

# Start landing page and bot concurrently
echo "Starting landing page (FastAPI) on http://127.0.0.1:8000"
uvicorn landing.app:app --reload --host 0.0.0.0 --port 8000 &
WEB_PID=$!
echo "Starting Telegram bot..."
python -m bot.main &
BOT_PID=$!

trap "echo 'Stopping services...'; kill $WEB_PID $BOT_PID" INT TERM
wait $WEB_PID $BOT_PID