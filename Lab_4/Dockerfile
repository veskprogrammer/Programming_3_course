FROM ghcr.io/astral-sh/uv:0.9.18 AS uv
FROM python:3.11-slim

COPY --from=uv /uv /usr/local/bin/uv
ENV UV_PYTHON_DOWNLOADS=never PYTHONUNBUFFERED=1
WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev
COPY url_shortener/ ./url_shortener/

CMD [".venv/bin/uvicorn", "url_shortener.app:app", "--host", "0.0.0.0", "--port", "8080"]
