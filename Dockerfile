# Zenivo, try it without a camera: docker compose up -d  (see docs/INSTALL.md)
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    ZENIVO_CAMERA=simulator

# ffmpeg is used for timelapse videos. opencv-python-headless needs no GUI libraries.
RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
RUN useradd --create-home --uid 10001 zenivo \
    && mkdir -p /app/data \
    && chown -R zenivo:zenivo /app/data
USER zenivo

VOLUME ["/app/data"]
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request,sys; sys.exit(0 if b'Zenivo' in urllib.request.urlopen('http://127.0.0.1:8080/api/version', timeout=4).read() else 1)"

# Camera comes from ZENIVO_CAMERA (default simulator); extra arguments are appended.
ENTRYPOINT ["sh", "-c", "exec python run_allsky.py --host 0.0.0.0 --port 8080 --camera \"${ZENIVO_CAMERA:-simulator}\" \"$@\"", "zenivo"]
