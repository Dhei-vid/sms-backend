FROM python:3.12-slim

# Increase system memory limits
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install lighter PyTorch first
# Install the current stable CPU version of PyTorch
RUN pip install --no-cache-dir torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu

# Then other dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Pre-load heavy models only if enabled
ARG ENABLE_ML_MODELS=false
ENV ENABLE_ML_MODELS=${ENABLE_ML_MODELS}

RUN if [ "$ENABLE_ML_MODELS" = "true" ]; then \
        echo "⚙️ Pre-loading SentenceTransformer model..."; \
        python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"; \
    else \
        echo "Skipping ML model preload (ENABLE_ML_MODELS not set to 'true')"; \
    fi

# 1. First make it executable (build phase)
RUN chmod +x docker-entrypoint.sh

# 2. Then set it as entrypoint (runtime)
ENTRYPOINT ["./docker-entrypoint.sh"]

CMD ["gunicorn", "ph_sms_api.wsgi:application", \
    "--bind", "0.0.0.0:8000", \
    "--timeout", "300", \
    "--workers", "1", \
    "--threads", "2", \
    "--preload"]