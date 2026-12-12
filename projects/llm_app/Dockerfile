FROM python:3.11-slim-trixie
COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /uvx /usr/local/bin/
WORKDIR /app
ENV PYTHONUNBUFFERED=1
ENV UV_COMPILE_BYTECODE=1
COPY ./pyproject.toml ./uv.lock /app/
RUN uv sync --locked --no-install-project --no-default-groups
COPY ./app ./app
RUN uv sync --locked --no-default-groups
ENV PATH="/app/.venv/bin:$PATH"
ENTRYPOINT ["uvicorn"]
CMD ["app.main:app", "--host", "0.0.0.0"]
