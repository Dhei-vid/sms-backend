# Use the official Python image
FROM python:3.12.6-slim

# Set the working directory
WORKDIR /app

# Install system dependencies for PostgreSQL
RUN apt-get update && apt-get install -y \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy project files
COPY . .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Make the entrypoint script executable
RUN chmod +x ./docker-entrypoint.sh

# Run the entrypoint script
ENTRYPOINT ["./docker-entrypoint.sh"]

# Run the Django server (using gunicorn for production)
#CMD ["gunicorn", "benion_ml.wsgi:application", "--bind", "0.0.0.0:8000"]
CMD ["gunicorn", "benion_ml.wsgi:application", "-w", "2", "--timeout", "120", "--preload", "-k", "sync", "--bind", "0.0.0.0:8000"]
