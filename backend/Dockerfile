# Build from the repository root: docker build -f backend/Dockerfile .
FROM python:3.12-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.10 /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY backend ./
RUN uv sync --locked --no-dev && .venv/bin/python -m compileall -q twiggy alembic

FROM python:3.12-slim
RUN useradd --create-home twiggy
WORKDIR /app/backend
COPY --chown=twiggy --from=build /app/backend ./
COPY --chown=twiggy data ../data
ENV PATH="/app/backend/.venv/bin:$PATH" PYTHONUNBUFFERED=1
USER twiggy
CMD ["python", "-m", "twiggy.start"]
