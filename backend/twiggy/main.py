import re
from asyncio import Semaphore
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from twiggy.agent.genie import Genie
from twiggy.agent.llm import build_router
from twiggy.api import auth, cart, catalogue, chat, foodie, groups, orders, places, suggestions
from twiggy.api.deps import MAX_REQUESTS_USING_DATABASE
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


def _origins_regex(origins: list[str]) -> str:
    """Origins may end in :* to allow any port."""
    return "|".join(re.escape(origin).replace(r"\*", r"\d+") for origin in origins)


def create_app() -> FastAPI:
    app = FastAPI(title="Twiggy", lifespan=lifespan)
    app.state.rate_limits = RateLimits()
    app.state.database_queue = Semaphore(MAX_REQUESTS_USING_DATABASE)
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=_origins_regex(get_settings().allowed_origins),
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type", "Last-Event-ID"],
    )
    app.add_exception_handler(DomainError, domain_error_response)
    for module in (auth, places, catalogue, cart, orders, chat, suggestions, foodie, groups):
        app.include_router(module.router)

    @app.head("/healthz", include_in_schema=False)
    @app.get("/healthz")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.state.genie = Genie(build_router(get_settings()))
    app.state.mcp = build_mcp()
    app.mount("/", build_mcp_app(app.state.mcp, get_settings()))
    return app


app = create_app()
