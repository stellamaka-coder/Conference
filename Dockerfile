FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Install Python dependencies using the committed lockfile
COPY pyproject.toml uv.lock ./

RUN uv sync --frozen --no-dev --no-install-project

# Copy backend source code
COPY src ./src

# These values are supplied separately for each service
ARG SERVICE_MODULE
ARG PORT

ENV SERVICE_MODULE=${SERVICE_MODULE}
ENV PORT=${PORT}
ENV PATH="/app/.venv/bin:$PATH"

EXPOSE ${PORT}

CMD ["sh", "-c", "uvicorn ${SERVICE_MODULE}.app:app --host 0.0.0.0 --port ${PORT} --app-dir /app/src"]
