FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements-api.txt .
RUN apt-get update && apt-get -y upgrade && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir -U pip setuptools \
 && pip install --no-cache-dir -r requirements-api.txt && pip uninstall -y setuptools pip && useradd -r -u 10001 app
COPY ml/__init__.py ml/train.py ml/model.joblib ml/
COPY services/__init__.py services/
COPY services/api services/api
USER 10001
EXPOSE 8000
CMD ["uvicorn", "services.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
