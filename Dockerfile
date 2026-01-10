FROM python:3.13-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY app/ ./app/
COPY static/ ./static/

# Create directories for mounts
RUN mkdir -p /photos /data /cache /config

# Default environment
ENV SLIMVIEW_SECRET_KEY=change-me-in-production
ENV SLIMVIEW_DIGIKAM_DB=/data/digikam4.db
ENV SLIMVIEW_PHOTOS_ROOT=/photos
ENV SLIMVIEW_CACHE_DIR=/cache
ENV SLIMVIEW_TOKENS_FILE=/config/tokens.json
ENV SLIMVIEW_CONFIG_FILE=/config/slimview.json
ENV SLIMVIEW_BASE_PATH=

EXPOSE 8080

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
