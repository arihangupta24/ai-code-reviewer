FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/requirements.txt backend/requirements-semgrep.txt /app/backend/
RUN pip install --no-cache-dir -r backend/requirements.txt -r backend/requirements-semgrep.txt
COPY backend /app/backend
RUN useradd --create-home reviewer && chown -R reviewer:reviewer /app
USER reviewer
EXPOSE 8001
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8001", "--http", "h11", "--loop", "asyncio"]
