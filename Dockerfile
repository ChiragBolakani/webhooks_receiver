FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install system deps for psycopg2
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies (repo root has requirements.txt)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy Django project (inner webhook_receiver folder)
COPY webhook_receiver ./webhook_receiver

WORKDIR /app/webhook_receiver

EXPOSE 8000

# Migrate and run; override in compose to add migrate
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "webhook_receiver.wsgi:application"]
