# Red de Acopio — MCP server (remote, Streamable HTTP on :8300).
FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PYTHONUTF8=1 LANG=C.UTF-8 LC_ALL=C.UTF-8
WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY server.py /app/server.py
EXPOSE 8300
CMD ["python", "-u", "server.py"]
