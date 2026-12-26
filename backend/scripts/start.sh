#!/bin/sh
set -e
alembic upgrade head
python -m twiggy.seed
# One worker: rate limits, the order simulator and live updates live in this process.
# Open live-update connections would otherwise block a restart.
exec uvicorn twiggy.main:app --host 0.0.0.0 --port "${PORT:-8000}" --workers 1 --timeout-graceful-shutdown 5
