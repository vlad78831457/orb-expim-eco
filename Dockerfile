FROM python:3.12-slim
WORKDIR /app
COPY src/requirements.txt src/requirements-dev.txt /app/src/
ARG DEV=0
ARG LLM=0
RUN pip install --no-cache-dir -r src/requirements.txt \
 && if [ "$DEV" = 1 ]; then pip install --no-cache-dir -r src/requirements-dev.txt; fi \
 && if [ "$LLM" = 1 ]; then pip install --no-cache-dir "anthropic>=0.40"; fi
# Ассистент на Claude — необязателен: сборка с LLM=1 и ANTHROPIC_API_KEY; без них — разбор по правилам.
COPY src /app/src
COPY data /app/data
ENV PYTHONPATH=/app/src EXPIM_DB=/data/expim.db EXPIM_SEED=/app/data/demo EXPIM_UPLOADS=/data
EXPOSE 8000
CMD ["uvicorn", "expim.app:main", "--factory", "--host", "0.0.0.0", "--port", "8000"]
