FROM python:3.11-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    POETRY_VIRTUALENVS_CREATE=false

WORKDIR /app

RUN pip install --no-cache-dir poetry==1.8.3

COPY pyproject.toml ./
RUN poetry install --no-root --only main

COPY src ./src
RUN poetry install --only main

# MCP server listens over SSE for remote agents; stdio for local
EXPOSE 8080
CMD ["python", "-m", "tcawheel.mcp_server", "--transport", "sse", "--port", "8080"]
