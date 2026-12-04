# Vinyl Vault — backend component
# Flask REST API served by gunicorn (production WSGI server).
# The database is NOT part of this image: it is either the local SQLite
# file or a PostgreSQL container injected via DATABASE_URL.

FROM python:3.12-slim

WORKDIR /app

# Install dependencies first to leverage Docker layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Application code (no database file baked into the image)
COPY app.py seed.sql ./

EXPOSE 5000

CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--timeout", "30", "app:app"]
