FROM python:3.12-slim

WORKDIR /app

# Copy only requirements first so Docker caches installed packages across code edits.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# Run migrations first, then start uvicorn on Render's dynamic $PORT (8000 locally).
CMD ["sh", "-c", "alembic upgrade head && uvicorn src.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
