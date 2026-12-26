# The screens and the server in one image.
FROM node:26-alpine AS screens
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
RUN npm run build

FROM python:3.15-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /bin/
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_NO_DEV=1 UV_PYTHON_DOWNLOADS=never
WORKDIR /app
# The dependencies change less than our code, so they get their own layer.
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-install-project
COPY README.md ./
COPY src/ src/
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-editable
COPY --from=screens /web/dist /srv/web

ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1 WEB_DIR=/srv/web
RUN useradd --no-create-home app
USER app
EXPOSE 8000
CMD ["uvicorn", "sales_agent.web.server:app", "--host", "0.0.0.0", "--port", "8000"]
