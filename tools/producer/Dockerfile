FROM node:22-bookworm-slim AS planner-ui
WORKDIR /ui
COPY planner-ui/package*.json ./
RUN npm ci
COPY planner-ui/ ./
RUN npm run build

FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1 PYTHONTZPATH=""
WORKDIR /app
COPY cafe/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt fastapi==0.115.12 uvicorn==0.34.2 imageio-ffmpeg==0.8.2 httpx==0.28.1 tzdata==2026.6
COPY cafe/synthesize.py ./piper_audio.py
COPY producer/*.py producer/*.html ./
COPY --from=planner-ui /ui/dist ./planner-ui
CMD ["python","-m","uvicorn","main:app","--host","0.0.0.0","--port","8092"]
