"""Prepares the database and serves the app in one process, so a sleeping server wakes quickly."""

import os

import uvicorn
from alembic.config import Config
from sqlalchemy.orm import Session

from alembic import command
from twiggy.config import BACKEND_DIR
from twiggy.db import get_engine
from twiggy.seed import seed


def prepare_database() -> None:
    command.upgrade(Config(BACKEND_DIR / "alembic.ini"), "head")
    with Session(get_engine()) as session, session.begin():
        seed(session)


if __name__ == "__main__":
    print("Preparing the database", flush=True)
    prepare_database()
    print("Database ready", flush=True)
    # One worker: rate limits, the order simulator and live updates live in this process.
    # Open live-update connections would otherwise block a restart.
    uvicorn.run(
        "twiggy.main:app",
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "8000")),
        workers=1,
        timeout_graceful_shutdown=5,
    )
