FROM node:24-bookworm-slim AS build
WORKDIR /web
COPY web/package*.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -m analyst
COPY --from=build /web/index.html /web/deals.json /web/labels.json /web/review.json ./web/
COPY review_model.py extractor.py api.py worker.py screen.py ./
USER analyst
ENV SQLITE_FILE=/home/analyst/deals.sqlite
CMD ["uvicorn","api:app","--host","0.0.0.0","--port","8000"]
