FROM node:22-slim AS ui
WORKDIR /ui
COPY ui/package*.json ./
RUN npm ci
COPY ui ./
RUN npm run build

FROM python:3.14-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY ml ./ml
COPY data ./data
COPY services ./services
COPY --from=ui /ui/dist ./ui/dist
ENV JWT_SECRET=change-me-in-deploy OLLAMA_URL=http://host.docker.internal:11434
CMD ["uvicorn", "services.copilot.app:app", "--host", "0.0.0.0", "--port", "8000"]
