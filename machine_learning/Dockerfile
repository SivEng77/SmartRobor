FROM python:3.12-slim
WORKDIR /app
COPY requirements-service.txt .
RUN pip install --no-cache-dir -r requirements-service.txt
COPY api api
COPY src src
COPY config config
COPY datasets/processed/poi_clean.csv datasets/processed/economic_census_clean.csv datasets/processed/business_market_analysis_simulated.csv datasets/processed/
COPY datasets/raw/economic_census_2022.sqlite datasets/raw/
COPY datasets/v2/grid.csv datasets/v2/
COPY datasets/v3/points.csv datasets/v3/
COPY reports/v3/census.csv reports/v3/registry_quality.csv reports/v3/province_sectors.csv reports/v3/dataset_utilization.csv reports/v3/
COPY --chown=10001:10001 datasets/v4/ datasets/v4/
COPY reports/v4/model_comparison.csv reports/v4/
COPY web web
COPY reports/v2/comparison.csv reports/v2/
USER 10001
# Align container port with SmartRobor's standard host-facing FastAPI port (8172).
EXPOSE 8172
HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=5 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8172/health', timeout=3)"]
CMD ["python","-m","uvicorn","api.main:app","--host","0.0.0.0","--port","8172"]
