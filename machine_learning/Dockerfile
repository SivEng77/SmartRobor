# syntax=docker/dockerfile:1
# Reproducible SmartRobor FastAPI AI microservice image built strictly from Git-tracked runtime files.
# Large/team-managed ML datasets are never baked into the image; mount them read-only at /data/datasets.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    SMARTROBOR_DATASETS_DIR=/data/datasets \
    AI_SERVICE_PORT=8172

WORKDIR /app

COPY requirements-service.txt ./
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --no-cache-dir -r requirements-service.txt

# Copy Git-tracked API, nested Python source packages (src/v7_5, src/core, ...), config, web UI,
# and small tracked reference assets only (no .gitignore'd external datasets).
COPY api ./api
COPY src ./src
COPY config ./config
COPY web ./web
COPY datasets/v3/points.csv ./datasets/v3/points.csv
COPY datasets/v5/questions.json ./datasets/v5/questions.json
COPY reports/v2/comparison.csv ./reports/v2/comparison.csv
COPY reports/v3/census.csv reports/v3/registry_quality.csv reports/v3/province_sectors.csv reports/v3/dataset_utilization.csv ./reports/v3/
COPY reports/v4/model_comparison.csv ./reports/v4/model_comparison.csv

# Non-root UID 10001 with writable runtime cache (.workbook) and read-only mount point (/data/datasets).
RUN useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin appuser \
    && mkdir -p /app/.workbook /data/datasets \
    && chown -R 10001:10001 /app/.workbook /data/datasets

USER 10001
EXPOSE 8172

# Check /ready (not bare process liveness) so Docker marks the service healthy ONLY when
# FastAPI is serving AND all required external ML datasets are provisioned (zero inference cost).
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=5 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8172/ready', timeout=3)"]

CMD ["python", "-m", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8172"]
