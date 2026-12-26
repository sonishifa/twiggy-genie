#!/bin/sh
set -e
alembic upgrade head
python -m twiggy.seed
# One worker: rate limits and the order simulator live in this process.
exec uvicorn twiggy.main:app --host 0.0.0.0 --port "${PORT:-8000}" --workers 1
