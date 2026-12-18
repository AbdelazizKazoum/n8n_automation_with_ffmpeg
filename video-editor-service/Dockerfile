FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-fastapi python3-uvicorn python3-pil python3-numpy \
    ffmpeg fonts-lato fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
RUN apt-get update && apt-get install -y --no-install-recommends librsvg2-bin && rm -rf /var/lib/apt/lists/*
WORKDIR /editor
ENV PYTHONDONTWRITEBYTECODE=1
COPY *.py ./
COPY studio/ ./studio/
EXPOSE 8000
CMD ["python3", "-m", "uvicorn", "editor:app", "--host", "0.0.0.0", "--port", "8000"]
