import os
import time
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from threading import Thread
from types import SimpleNamespace
from unittest.mock import Mock

import httpx2
import pytest
import uvicorn
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, delete, event, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from alembic import command
from tests.mcp_support import connect
from twiggy.api.deps import get_session
from twiggy.config import BACKEND_DIR, get_settings
from twiggy.core import lifecycle, maps, weather
from twiggy.core.accounts import ProfileData, create_user, issue_token
from twiggy.db import get_engine
from twiggy.main import create_app
from twiggy.models import Diet, TokenKind, User
from twiggy.seed import seed

ADMIN_URL = make_url(os.environ.get("TEST_DATABASE_URL", "postgresql+psycopg:///postgres"))


@pytest.fixture(scope="session")
def engine(worker_id):
    """A migrated, seeded database private to this xdist worker."""
    name = f"twiggy_test_{worker_id}"
    admin = create_engine(ADMIN_URL, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f"DROP DATABASE IF EXISTS {name} WITH (FORCE)"))
        connection.execute(text(f"CREATE DATABASE {name}"))

    engine = create_engine(ADMIN_URL.set(database=name))
    config = Config(BACKEND_DIR / "alembic.ini")
    with engine.begin() as connection:
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
    with Session(engine) as session:
        seed(session)
        session.commit()
    yield engine

    engine.dispose()
    with admin.connect() as connection:
        connection.execute(text(f"DROP DATABASE {name} WITH (FORCE)"))
    admin.dispose()


@pytest.fixture
def db(engine):
    """A session whose work, commits included, is rolled back after the test."""
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def client(db):
    """An API client whose requests share the test's rolled-back session."""

    def shared_session():
        try:
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise

    app = create_app()
    app.dependency_overrides[get_session] = shared_session
    return TestClient(app)


@pytest.fixture
def make_user(db):
    def make(diet="nonveg", allergens=(), city="Bengaluru", budget=500):
        profile = ProfileData(
            address="12 Test Street",
            city=city,
            diet=Diet(diet),
            allergens=list(allergens),
            budget=budget,
        )
        return create_user(db, **profile.model_dump())

    return make


@pytest.fixture
def clock(monkeypatch):
    """Controls the time that domain code sees."""
    return FakeClock(monkeypatch)


class FakeClock:
    def __init__(self, monkeypatch):
        self.now = datetime(2026, 12, 26, 13, 0, tzinfo=UTC)
        monkeypatch.setattr("twiggy.core.clock.utc_now", lambda: self.now)

    def advance(self, **duration):
        self.now += timedelta(**duration)


@pytest.fixture
def auth_headers(db):
    def headers(user):
        return {"Authorization": f"Bearer {issue_token(db, user.id, TokenKind.SESSION)}"}

    return headers


@contextmanager
def count_queries(db):
    statements = []

    def record(_connection, _cursor, statement, *_):
        statements.append(statement)

    connection = db.connection()
    event.listen(connection, "before_cursor_execute", record)
    try:
        yield statements
    finally:
        event.remove(connection, "before_cursor_execute", record)


@pytest.fixture(autouse=True)
def no_background_ticker(monkeypatch):
    """Tests advance orders themselves instead of racing a thread."""
    monkeypatch.setattr(lifecycle.ticker, "ensure_running", lambda: None)


@pytest.fixture(autouse=True)
def forecast(monkeypatch):
    """Replaces the weather service. Set its return value or error as needed."""
    fetch = Mock(side_effect=httpx2.ConnectError("no network in tests"))
    monkeypatch.setattr(weather, "_fetch", fetch)
    monkeypatch.setattr(weather, "_cache", {})
    return fetch


@pytest.fixture(autouse=True)
def backup_forecast(monkeypatch):
    """Replaces the weather service asked when the first one fails."""
    fetch = Mock(side_effect=httpx2.ConnectError("no network in tests"))
    monkeypatch.setattr(weather, "_fetch_backup", fetch)
    return fetch


@pytest.fixture(autouse=True, name="maps")
def map_services(monkeypatch):
    """Replaces the address and road services. Set a return value or error as needed."""
    offline = httpx2.ConnectError("no network in tests")
    services = SimpleNamespace(address=Mock(side_effect=offline), route=Mock(side_effect=offline))
    monkeypatch.setattr(maps, "_fetch_address", services.address)
    monkeypatch.setattr(maps, "_fetch_route", services.route)
    return services


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture(scope="session")
def server(engine):
    """A real server on this worker's database, for tests that need true HTTP."""
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("DATABASE_URL", engine.url.render_as_string(hide_password=False))
        get_settings.cache_clear()
        get_engine.cache_clear()
        app = create_app()
        server = uvicorn.Server(uvicorn.Config(app, port=0, log_level="warning"))
        thread = Thread(target=server.run, daemon=True)
        thread.start()
        while not server.started:
            assert thread.is_alive()
            time.sleep(0.01)
        port = server.servers[0].sockets[0].getsockname()[1]
        yield SimpleNamespace(app=app, url=f"http://127.0.0.1:{port}")
        server.should_exit = True
        thread.join(5)
        get_engine().dispose()
    get_settings.cache_clear()
    get_engine.cache_clear()


@pytest.fixture
def live_server(server, engine):
    """The real server, with every user it creates removed afterwards."""
    yield server.url
    with Session(engine) as session, session.begin():
        session.execute(delete(User))


@pytest.fixture
def eval_token(live_server):
    def create(diet="nonveg", allergens=(), city="Bengaluru", budget=500):
        profile = {"diet": diet, "allergens": list(allergens), "city": city, "budget": budget}
        return httpx2.post(f"{live_server}/api/eval/token", json=profile).json()["token"]

    return create


@pytest.fixture
def mcp_user(live_server, eval_token):
    """Connect to the MCP server as a new user with the given profile."""
    return lambda **profile: connect(f"{live_server}/mcp", eval_token(**profile))
