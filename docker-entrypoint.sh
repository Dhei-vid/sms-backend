#!/bin/sh

echo "### ENVIRONMENT VARIABLES ###"
printenv | grep -E 'DATABASE|RUN_SEEDERS'
echo "#############################"

echo "Running Benion ML Django Startup Script..."

# Verify database connection
echo "🔌 Testing database connection..."
python -c "
import django
from django.db import connection
try:
    connection.ensure_connection()
    print('✅ Database connection successful')
except Exception as e:
    print(f'❌ Database connection failed: {e}')
    raise
"

# Pre-load heavy ML models
echo "⚙️ Pre-loading ML models..."
python -c "
try:
    from sentence_transformers import SentenceTransformer
    print('✅ Successfully loaded sentence-transformers')
except Exception as e:
    print(f'❌ Error loading sentence-transformers: {e}')
    raise
"

# Apply database migrations
echo "🔍 Checking for migrations..."
python manage.py showmigrations

echo "🗄️ Applying database migrations..."
python manage.py migrate --noinput -v 3

# Run seeder if needed
echo "🌱 Checking seeders configuration..."
if [ "$RUN_SEEDERS" = "true" ]; then
    echo "Running database seeders..."
    python manage.py seed
else
    echo "Skipping seeders (RUN_SEEDERS=$RUN_SEEDERS)"
fi

# Collect static files
echo "📁 Collecting static files..."
python manage.py collectstatic --noinput

# Start the server
echo "🖥️ Starting the server..."
exec gunicorn benion_ml.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 1 \
    --threads 2 \
    --timeout 300 \
    --preload \
    --access-logfile - \
    --error-logfile - \
    --capture-output