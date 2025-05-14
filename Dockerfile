# Use the official Python image
FROM python:3.12.6-slim

# Set the working directory
WORKDIR /app

# Copy project files
COPY . .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Make the entrypoint script executable
RUN chmod +x ./entrypoint.sh

# Run the entrypoint script
ENTRYPOINT ["./entrypoint.sh"]

# Run the Django server (using gunicorn for production)
CMD ["gunicorn", "benion_ml_api.wsgi:application", "--bind", "0.0.0.0:8000"]
