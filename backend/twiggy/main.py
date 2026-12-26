from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from twiggy.agent.genie import Genie
from twiggy.agent.llm import build_router
from twiggy.api import auth, cart, catalogue, chat, orders
from twiggy.api.errors import domain_error_response
from twiggy.api.rate_limit import RateLimits
from twiggy.config import get_settings
from twiggy.core import lifecycle
from twiggy.core.errors import DomainError
from twiggy.mcp_server.server import build_mcp, build_mcp_app


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Resume orders that were in progress when the server last stopped."""
    lifecycle.ticker.ensure_running()
    async with app.state.mcp.session_manager.run():
        yield


def create_app() -> FastAPI:
    app = FastAPI(title="Twiggy", lifespan=lifespan)
    app.state.rate_limits = RateLimits()
    app.add_exception_handler(DomainError, domain_error_response)
    for module in (auth, catalogue, cart, orders, chat):
        app.include_router(module.router)

    @app.get("/healthz")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.state.genie = Genie(build_router(get_settings()))
    app.state.mcp = build_mcp()
    app.mount("/", build_mcp_app(app.state.mcp, get_settings()))
    return app


app = create_app()
