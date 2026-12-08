FROM node:22-bookworm-slim AS terminal-build
WORKDIR /src/terminal
COPY terminal/package.json ./
RUN npm install --ignore-scripts
COPY terminal/ ./
COPY hive/community/scenarios.json hive/community/transfer.json /src/hive/community/
RUN npm test && npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -u 10001 -m hive && mkdir /data && chown hive:hive /data
COPY hive ./hive
COPY --from=terminal-build /src/terminal/dist ./terminal/dist
USER hive
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
CMD ["python", "-m", "hive.bot"]
