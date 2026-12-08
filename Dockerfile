FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

COPY docker/entrypoint.sh /usr/local/bin/entrypoint.sh
# Windows-та сақталған файлдағы CRLF жол соңын түзетеміз
RUN sed -i 's/\r$//' /usr/local/bin/entrypoint.sh && chmod +x /usr/local/bin/entrypoint.sh

COPY . .

EXPOSE 8000
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
