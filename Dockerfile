FROM node:22-slim AS ui
WORKDIR /ui
COPY ui/package*.json ./
RUN npm ci
COPY ui ./
RUN npm run build

FROM python:3.14-slim
WORKDIR /app
COPY requirements.txt .
RUN apt-get update && apt-get -y upgrade && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir -r requirements.txt \
 && pip uninstall -y setuptools pip && useradd -r -u 10001 app
COPY ml ./ml
RUN mkdir -p data && python ml/gen_data.py  # deterministic synthetic data (seed 7); data/ is not in the build context
COPY services ./services
COPY --from=ui /ui/dist ./ui/dist
ENV OLLAMA_URL=http://host.docker.internal:11434 DATABASE_URL=sqlite:////tmp/rupeeradar.db FEEDBACK_LOG=/tmp/copilot_feedback.jsonl
USER 10001
CMD ["uvicorn", "services.copilot.app:app", "--host", "0.0.0.0", "--port", "8000"]
