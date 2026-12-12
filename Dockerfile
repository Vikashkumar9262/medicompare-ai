FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr && rm -rf /var/lib/apt/lists/*
COPY backend/requirements.txt backend/requirements.txt
COPY requirements-worker.txt requirements-worker.txt
RUN pip install --no-cache-dir -r requirements-worker.txt
COPY backend backend
COPY pipelines pipelines
COPY deep_learning deep_learning
COPY machine_learning machine_learning
COPY data data
EXPOSE 8000
CMD ["uvicorn","backend.app.main:app","--host","0.0.0.0","--port","8000"]
