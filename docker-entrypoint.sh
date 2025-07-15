#!/bin/sh

# Fail immediately on any error
set -euo pipefail

echo "### ENVIRONMENT VARIABLES ###"
printenv | grep -E 'DATABASE|SEED|DEBUG' || echo "No relevant env vars found"
echo "#############################"

echo "🚀 Starting Benion ML Django Application"

# Database connection check with retries
echo "🔌 Testing database connection..."
max_retries=5
count=0

while [ $count -lt $max_retries ]; do
    if python -c "
import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'benion_ml.settings')
django.setup()
from django.db import connection
connection.ensure_connection()
    "; then
        echo "✅ Database connection successful"
        break
    else
        count=$((count+1))
        echo "⚠️ Attempt $count/$max_retries failed. Retrying in 5 seconds..."
        sleep 5
    fi
done

if [ $count -eq $max_retries ]; then
    echo "❌ Failed to connect to database after $max_retries attempts"
    exit 1
fi

# Apply database migrations
echo "🗄️ Running migrations..."
python manage.py migrate --noinput -v 3

# Conditional data seeding
echo "🌱 Seeders configuration: RUN_SEEDERS=${RUN_SEEDERS:-false}"
if [ "${RUN_SEEDERS:-false}" = "true" ]; then
    echo "Running database seeders..."
    python manage.py seed --verbosity 2
else
    echo "Skipping seeders (set RUN_SEEDERS=true to enable)"
fi

# Load ML model (moved from Dockerfile build step)
echo "⚙️ Loading ML model..."
python -c "
try:
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer('all-MiniLM-L6-v2', device='cpu')
    print(f'✅ Model loaded on device: {model.device}')
except Exception as e:
    print(f'❌ Model loading failed: {e}')
    raise
"

# Collect static files
echo "📁 Collecting static files..."
python manage.py collectstatic --noinput --clear

# Start server
echo "🖥️ Starting server with Gunicorn..."
exec gunicorn benion_ml.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 1 \
    --threads 2 \
    --timeout 300 \
    --preload \
    --access-logfile - \
    --error-logfile - \
    --capture-output