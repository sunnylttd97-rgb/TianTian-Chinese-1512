# Triển khai một cổng (Render, Railway, Fly.io, Google Cloud Run…)
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends curl unzip nodejs npm && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV REFLEX_TELEMETRY_ENABLED=false PORT=3000 PYTHONUNBUFFERED=1
# Dựng sẵn giao diện lúc build để app khởi động nhanh hơn
RUN reflex init --loglevel warning >/dev/null 2>&1 || true
EXPOSE 3000
HEALTHCHECK --interval=60s --timeout=10s --start-period=300s CMD curl -fs http://localhost:${PORT}/ping || exit 1
CMD reflex run --env prod --single-port --frontend-port ${PORT} --backend-host 0.0.0.0
