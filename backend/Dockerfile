FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ ./backend/
COPY scripts/ ./scripts/
COPY frontend/ ./frontend/

EXPOSE 8000

ENV PYTHONPATH=/app

CMD ["python", "backend/main.py"]
