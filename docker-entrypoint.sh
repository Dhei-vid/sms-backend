#!/bin/sh

echo "Running Benion ML Django Startup Script..."

# Apply database migrations
echo "🗄️ Applying database migrations..."
python manage.py migrate --noinput

# Run seeder if needed
echo "🌱 Running database seeder..."
# Run all seeders
python manage.py seed

# Run specific seeder
#python manage.py seed --class users

# Collect static files
echo "📁 Collecting static files..."
python manage.py collectstatic --noinput

# Start the server
echo "🖥️ Starting the server..."
exec "$@"
