FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update \
    && apt-get install --yes --no-install-recommends git \
    && useradd --system --uid 10001 --create-home --shell /usr/sbin/nologin regression-radar \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml README.md ./
COPY configs/ configs/
COPY src/ src/
RUN python -m pip install --upgrade pip \
    && python -m pip install ".[api]"

USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/ready', timeout=2)" || exit 1

CMD ["uvicorn", "regression_radar.api:app", "--host", "0.0.0.0", "--port", "8000", "--log-level", "info"]
