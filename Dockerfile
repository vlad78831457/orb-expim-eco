# Образ бэкенда: api (контроллеры + модули), db (миграции), pytest (тесты частей). Веб — отдельный образ web/Dockerfile.
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt requirements-dev.txt /app/
ARG DEV=0
ARG LLM=0
RUN pip install --no-cache-dir -r requirements.txt \
 && if [ "$DEV" = 1 ]; then pip install --no-cache-dir -r requirements-dev.txt; fi \
 && if [ "$LLM" = 1 ]; then pip install --no-cache-dir "anthropic>=0.40"; fi
# Ассистент на Claude — необязателен: сборка с LLM=1 и ANTHROPIC_API_KEY; без них — разбор по правилам.
COPY core /app/core
COPY gateways /app/gateways
COPY modules /app/modules
COPY api /app/api
COPY db /app/db
# Части — пакеты одного пространства имён expim: каждая src/ в путь Python (новый модуль подхватится при сборке).
RUN ls -d /app/*/src /app/modules/*/src > "$(python -c 'import site; print(site.getsitepackages()[0])')/expim.pth"
ENV EXPIM_DB=/db/expim.db PYTHONDONTWRITEBYTECODE=1
EXPOSE 8000
CMD ["uvicorn", "expim.api.app:main", "--factory", "--host", "0.0.0.0", "--port", "8000"]
