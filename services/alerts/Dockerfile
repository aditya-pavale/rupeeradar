FROM python:3.13-slim
RUN pip install --no-cache-dir redis && useradd -r -u 10001 app
COPY services/alerts/consumer.py /app/consumer.py
USER 10001
CMD ["python", "/app/consumer.py"]
