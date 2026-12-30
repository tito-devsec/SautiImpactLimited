FROM python:3.15-slim
WORKDIR /service
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY pyproject.toml alembic.ini requirements.lock ./
COPY app ./app
COPY migrations ./migrations
ARG SEMANTIC=false
RUN pip install --no-cache-dir -r requirements.lock && if [ "$SEMANTIC" = true ]; then pip install --no-cache-dir -c requirements.lock ".[semantic]"; else pip install --no-deps --no-cache-dir .; fi && pip check && useradd --uid 10001 --no-create-home sauti
USER 10001
EXPOSE 8000
CMD ["uvicorn","app.main:app","--host","0.0.0.0","--no-access-log","--no-proxy-headers"]
