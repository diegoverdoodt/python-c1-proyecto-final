From python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir pandas requests

COPY carga_inicial.py .

CMD ["python", "carga_inicial.py"]