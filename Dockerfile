FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements*.txt ./
RUN pip install --no-cache-dir -r requirements-lock.txt && useradd --create-home --uid 10001 schoolbrug
COPY --chown=schoolbrug:schoolbrug . .
RUN mkdir -p /app/media /app/staticfiles && chown -R schoolbrug:schoolbrug /app/media /app/staticfiles
USER schoolbrug
EXPOSE 8000
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "2"]
