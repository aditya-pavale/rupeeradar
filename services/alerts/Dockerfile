FROM python:3.13-slim
RUN apt-get update && apt-get -y upgrade && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir kafka-python==3.0.13 && pip uninstall -y setuptools pip && useradd -r -u 10001 app
COPY services/alerts/consumer.py /app/consumer.py
USER 10001
CMD ["python", "/app/consumer.py"]
