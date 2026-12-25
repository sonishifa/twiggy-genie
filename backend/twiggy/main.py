from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from twiggy.api import auth, cart, catalogue, orders
from twiggy.api.errors import domain_error_response
from twiggy.api.rate_limit import RateLimits
from twiggy.core import lifecycle
from twiggy.core.errors import DomainError


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Resume orders that were in progress when the server last stopped."""
    lifecycle.ticker.ensure_running()
    yield


def create_app() -> FastAPI:
    app = FastAPI(title="Twiggy", lifespan=lifespan)
    app.state.rate_limits = RateLimits()
    app.add_exception_handler(DomainError, domain_error_response)
    for module in (auth, catalogue, cart, orders):
        app.include_router(module.router)

    @app.get("/healthz")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
