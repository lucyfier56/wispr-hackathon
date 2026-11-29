# ---- 1. build the React app -------------------------------------------------
FROM node:20-alpine AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ .
RUN npm run build

# ---- 2. Python runtime: FastAPI serves the API and the built app on :8000 ----
FROM python:3.11-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 DATA_DIR=/data SPEAKER_MODEL_DIR=/models
WORKDIR /app
COPY server/requirements.txt .
RUN pip install --no-cache-dir --disable-pip-version-check -r requirements.txt
# Voice models for the speaker layer (~29 MB, checksum-pinned). A failed download doesn't
# fail the build: Galla then runs without voiceprints and says so in /api/status.
COPY server/scripts/fetch_models.py /tmp/fetch_models.py
RUN python /tmp/fetch_models.py /models
COPY server/ .
COPY --from=web /web/dist ./static
RUN mkdir -p /data
EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=3s --start-period=10s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health')"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
