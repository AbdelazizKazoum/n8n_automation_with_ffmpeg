# Separate evaluation runtime. Production editor image and Compose stay unchanged.
FROM n8n-video-editor-service
USER root
RUN apt-get update && apt-get install -y --no-install-recommends \
    nodejs libnspr4 libnss3 libatk1.0-0 libatk-bridge2.0-0 libcups2 \
    libdrm2 libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 \
    libgbm1 libasound2 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /prototype
ENV PYTHONDONTWRITEBYTECODE=1
