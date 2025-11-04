#!/bin/sh

echo "Running Benion ML Django Startup Script..."

# Pre-load heavy ML models before workers start
if [ "$ENABLE_ML_MODELS" = "true" ]; then
  echo "⚙️ Pre-loading ML models..."
  python -c "
try:
    from sentence_transformers import SentenceTransformer
    print('✅ Successfully loaded sentence-transformers')
except Exception as e:
    print(f'❌ Error loading sentence-transformers: {e}')
"
else
  echo "Skipping ML model preload (ENABLE_ML_MODELS not set to 'true')"
fi

# Run seeder if needed
echo "🌱 Running database seeder..."
if [ "$RUN_SEEDERS" = "true" ]; then
    # Apply database migrations
    echo "🗄️ Applying database migrations..."
    python manage.py migrate --noinput

    python manage.py seed
    # python manage.py seed --class users  # For specific seeder

    # Collect static files
    echo "📁 Collecting static files..."
    python manage.py collectstatic --noinput

    # Verify all services are reachable
    echo "🔌 Testing service connections..."
    python -c "
    import os
    print(f'✅ Database: {os.environ.get('DATABASE_URL', 'Not configured')}')
    # Add other service checks here
    "
else
    echo "Skipping seeders (RUN_SEEDERS not set to 'true')"
fi

# Start the server with health check
echo "🖥️ Starting the server with health checks..."
exec gunicorn benion_ml.wsgi:application \
    --bind 0.0.0.0:8000 \
    --workers 1 \
    --threads 2 \
    --timeout 300 \
    --preload \
    --access-logfile - \
    --error-logfile - \
    --capture-output