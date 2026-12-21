# One-port deployment (Render, Railway, Fly.io, Google Cloud Run...)
# The web pages are built once while the image is built, so the running server
# never starts Node and fits in a small free instance (about 230 MB of memory).
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends curl unzip nodejs npm && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt uvicorn
COPY . .
ENV REFLEX_TELEMETRY_ENABLED=false PYTHONUNBUFFERED=1 PORT=10000
# Build the pages now. The browser later talks to the server on the same address.
RUN REFLEX_FRONTEND_PORT=8000 REFLEX_BACKEND_PORT=8000 reflex export --frontend-only --no-zip --loglevel warning
EXPOSE 10000
HEALTHCHECK --interval=60s --timeout=10s --start-period=120s CMD curl -fs http://localhost:${PORT}/ping || exit 1
# Serve the built pages and the app from one small Python process.
CMD exec env __REFLEX_MOUNT_FRONTEND_COMPILED_APP=true __REFLEX_SKIP_COMPILE=true REFLEX_ENV_MODE=prod \
    python -m uvicorn --factory reflex.utils.exec:_backend_app --host 0.0.0.0 --port ${PORT} --proxy-headers --forwarded-allow-ips "*"
    
