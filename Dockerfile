# ============================================================
# DAILY AUTOMATION - DOCKER IMAGE
# Runs on any cloud: VPS, Railway, Render, Fly.io, AWS, GCP, Azure
# ============================================================
FROM python:3.13-slim

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libsm6 libxext6 libxrender-dev libglib2.0-0 \
    fonts-dejavu-core fonts-liberation2 fonts-noto-color-emoji \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first (for caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create directories for persistent data
RUN mkdir -p /app/daily_content/videos /app/daily_content/thumbnails /app/daily_content/metadata /app/daily_assets

# Environment variables (override at runtime)
ENV PYTHONUNBUFFERED=1
ENV TZ=UTC

# Copy entrypoint script
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Default command - runs cron for daily 2 AM UTC
ENTRYPOINT ["/entrypoint.sh"]