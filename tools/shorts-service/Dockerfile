FROM node:22-bookworm-slim AS browser-client
WORKDIR /client
COPY tools/shorts-service/package*.json ./
RUN npm ci --omit=dev

FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1 \
    CHROMIUM_PATH=/usr/bin/chromium SHORTS_REPO=/repo
RUN apt-get update && apt-get install -y --no-install-recommends \
      chromium ffmpeg fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir fastapi==0.115.12 uvicorn==0.34.2 numpy==2.5.5 scipy==1.18.1 Pillow==11.3.0
COPY --from=browser-client /usr/local/bin/node /usr/local/bin/node
COPY --from=browser-client /client/node_modules /app/node_modules
WORKDIR /app
COPY tools/producer/*.py tools/producer/shorts*.mjs tools/producer/shorts.html ./
COPY prototypes/french-conversation /repo/prototypes/french-conversation
COPY prototypes/host-motion/motion.mjs /repo/prototypes/host-motion/motion.mjs
COPY video-editor-service/studio/hosts.py video-editor-service/studio/vector.py /repo/video-editor-service/studio/
EXPOSE 8093
CMD ["python", "-m", "uvicorn", "shorts_main:app", "--host", "0.0.0.0", "--port", "8093"]
