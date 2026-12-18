# Multi-stage build: dependencies in a builder layer, slim non-root runtime, no secrets baked in.
FROM python:3.12-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.12-slim
RUN useradd --create-home --uid 10001 app && mkdir -p /data && chown app /data
COPY --from=builder /install /usr/local
WORKDIR /app
COPY src/ ./
USER app
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=3s CMD python -c "import urllib.request;urllib.request.urlopen('http://localhost:8080/health')"
CMD ["uvicorn", "local_app:app", "--host", "0.0.0.0", "--port", "8080"]
