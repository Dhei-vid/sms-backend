FROM python:3.12-slim

# Increase system memory limits
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install lighter PyTorch first
RUN pip install --no-cache-dir torch==2.0.1 --index-url https://download.pytorch.org/whl/cpu

# Then other dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Pre-load heavy models
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

CMD ["gunicorn", \
     "benion_ml.wsgi:application", \
     "--bind", "0.0.0.0:8000", \
     "--timeout", "300", \
     "--workers", "1", \
     "--threads", "2", \
     "--preload"]