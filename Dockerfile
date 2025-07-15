# Use official Python slim image
FROM python:3.12-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive \
    PIP_NO_CACHE_DIR=1

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Install pinned versions of PyTorch and related packages
RUN pip install --no-cache-dir \
    torch==2.1.2+cpu \
    torchvision==0.16.2+cpu \
    torchaudio==2.1.2+cpu \
    --index-url https://download.pytorch.org/whl/cpu

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir sentence-transformers==2.2.2

# Verify installed versions
RUN python -c "\
import torch, transformers, sentence_transformers as st; \
print(f'PyTorch: {torch.__version__}'); \
print(f'Transformers: {transformers.__version__}'); \
print(f'Sentence-Transformers: {st.__version__}')"

# Copy application code (with .dockerignore in place)
COPY . .

# Make entrypoint executable
RUN chmod +x docker-entrypoint.sh

# Set entrypoint and default command
ENTRYPOINT ["./docker-entrypoint.sh"]
CMD ["gunicorn", "benion_ml.wsgi:application", \
    "--bind", "0.0.0.0:8000", \
    "--timeout", "300", \
    "--workers", "1", \
    "--threads", "2", \
    "--preload"]