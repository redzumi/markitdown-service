FROM python:3.13-slim-bullseye

ENV DEBIAN_FRONTEND=noninteractive
ENV EXIFTOOL_PATH=/usr/bin/exiftool
ENV FFMPEG_PATH=/usr/bin/ffmpeg

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    exiftool \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install markitdown from local source
COPY markitdown/packages/markitdown /tmp/markitdown
COPY markitdown/packages/markitdown-sample-plugin /tmp/markitdown-sample-plugin
RUN pip install --no-cache-dir \
    "/tmp/markitdown[all]" \
    /tmp/markitdown-sample-plugin

# Install API dependencies
RUN pip install --no-cache-dir \
    fastapi \
    uvicorn[standard] \
    python-multipart

COPY app/ /app/

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
