FROM public.ecr.aws/docker/library/python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src:/app/vendor/engine-v1.1-review/src

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates libgomp1 libstdc++6 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-prod.lock ./requirements-prod.lock
RUN python -m pip install --no-cache-dir --upgrade "pip==26.3" \
    && python -m pip install --no-cache-dir --require-hashes -r requirements-prod.lock

COPY src ./src
COPY vendor/adineh_v163/package/core_engine/data ./vendor/adineh_v163/package/core_engine/data
COPY vendor/adineh_v163/package/iran_ingredient_bank ./vendor/adineh_v163/package/iran_ingredient_bank
COPY vendor/adineh_v163/README.md ./vendor/adineh_v163/README.md
COPY vendor/README.md ./vendor/README.md
COPY vendor/Adineh_Internal_Research_Engine_v1_1_Patched.zip ./vendor/Adineh_Internal_Research_Engine_v1_1_Patched.zip

RUN python -m adineh.v1_1_vendor \
    --archive vendor/Adineh_Internal_Research_Engine_v1_1_Patched.zip \
    --vendor-dir vendor

RUN groupadd --system app \
    && useradd --system --gid app --home-dir /app app \
    && chown -R app:app /app

USER app

ENV PORT=8000

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.getenv('PORT','8000')+'/health', timeout=3)"

CMD ["sh", "-c", "uvicorn adineh.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
