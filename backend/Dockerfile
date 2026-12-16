FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 FLASK_APP=app
WORKDIR /srv

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN useradd --no-create-home appuser
USER appuser

EXPOSE 5000
# Migracje są idempotentne, więc uruchamiamy je przy każdym starcie.
# Timeout 120 s, bo odpowiedź chatbota może trwać dłużej niż domyślne 30 s.
CMD ["sh", "-c", "flask db upgrade && exec gunicorn -b 0.0.0.0:5000 -k gthread -w 2 --threads 8 --timeout 120 'app:create_app()'"]
