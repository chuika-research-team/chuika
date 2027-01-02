
FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

# Устанавливаем только backend-зависимости
COPY pyproject.toml uv.lock .python-version ./

RUN uv sync \
    --frozen \
    --no-dev \
    --no-default-groups \
    --group backend \
    --no-install-project

# Копируем исходники
COPY .env ./
COPY common ./common
COPY src ./src

EXPOSE 8000

CMD ["uvicorn", "src.backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
