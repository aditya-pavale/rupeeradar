FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt && useradd -r -u 10001 app
COPY ml/__init__.py ml/train.py ml/model.joblib ml/
COPY services/__init__.py services/
COPY services/api services/api
USER 10001
EXPOSE 8000
CMD ["uvicorn", "services.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
