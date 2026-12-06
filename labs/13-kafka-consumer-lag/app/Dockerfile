FROM python:3.12-slim
RUN pip install --no-cache-dir confluent-kafka==2.12.2
COPY producer.py worker.py /app/
