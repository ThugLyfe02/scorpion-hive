FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && useradd -u 10001 -m hive && mkdir /data && chown hive:hive /data
COPY hive ./hive
USER hive
ENV PYTHONDONTWRITEBYTECODE=1
CMD ["python", "-m", "hive.bot"]
