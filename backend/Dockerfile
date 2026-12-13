FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY scripts ./scripts
COPY seed ./seed
COPY pytest.ini ./

RUN mkdir -p data .cache/wms

EXPOSE 8787

# --loop asyncio keeps the optional MAGMA_RESOLVE_IP DNS override working.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8787", "--loop", "asyncio"]
