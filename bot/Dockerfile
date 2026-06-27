# Red de Acopio — Telegram bot (Hermes). Long-polling, no public port needed.
FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONUTF8=1 LANG=C.UTF-8 LC_ALL=C.UTF-8
WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY bot.py /app/bot.py
CMD ["python", "-u", "bot.py"]
