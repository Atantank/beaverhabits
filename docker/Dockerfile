FROM python:3.14-slim AS python-base
ENV UV_COMPILE_BYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=Asia/Yekaterinburg \
    TIME_ZONE=Asia/Yekaterinburg \
    \
    PYSETUP_PATH="/opt/pysetup" \
    VENV_PATH="/opt/pysetup/.venv"
ENV PATH="$VENV_PATH/bin:$PATH"


FROM python-base AS builder-base
RUN apt-get update && apt-get install --no-install-recommends -y \
        build-essential \
        libffi-dev \
        libssl-dev \
        curl \
        ca-certificates \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*
WORKDIR $PYSETUP_PATH
COPY --from=ghcr.io/astral-sh/uv:0.13.16 /uv /uvx /bin/

COPY uv.lock pyproject.toml ./
RUN uv sync --frozen --no-install-project --no-dev -v

FROM python-base AS production
EXPOSE 8080
COPY --from=builder-base $PYSETUP_PATH $PYSETUP_PATH
WORKDIR /app
COPY start.sh .
COPY beaverhabits ./beaverhabits
COPY statics ./statics
COPY healthcheck.py .
RUN sed -i 's/\r$//' start.sh && \
    mkdir -p /app/.user && \
    chmod -R g+w /app && \
    chown -R nobody:nogroup /app
USER nobody

HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
    CMD python healthcheck.py

CMD ["sh", "start.sh", "prd"]
