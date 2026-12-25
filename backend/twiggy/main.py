from fastapi import FastAPI

from twiggy.api import auth
from twiggy.api.errors import domain_error_response
from twiggy.api.rate_limit import RateLimits
from twiggy.core.errors import DomainError


def create_app() -> FastAPI:
    app = FastAPI(title="Twiggy")
    app.state.rate_limits = RateLimits()
    app.add_exception_handler(DomainError, domain_error_response)
    app.include_router(auth.router)

    @app.get("/healthz")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
