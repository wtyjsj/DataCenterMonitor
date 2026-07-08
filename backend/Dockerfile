FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/ .
COPY scripts/ ./scripts/
COPY frontend/ ./frontend
COPY ../../Data ./Data

EXPOSE 8000

CMD ["python", "main.py"]
