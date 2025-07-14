FROM python:3.12.6-slim

# Install system dependencies as root
RUN apt-get update && apt-get install -y \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Create a non-root user
RUN useradd -m appuser && \
    mkdir -p /app && \
    chown appuser:appuser /app

WORKDIR /app

# Copy files (retain root ownership for pip install)
COPY --chown=appuser:appuser . .

# Install Python deps as root (required for system-linked packages like psycopg2)
RUN pip install --no-cache-dir -r requirements.txt

# Switch to non-root user
USER appuser

# Run entrypoint and app
ENTRYPOINT ["./docker-entrypoint.sh"]
CMD ["gunicorn", "benion_ml.wsgi:application", "-w", "2", "--timeout", "120", "--preload", "-k", "sync", "--bind", "0.0.0.0:8000"]