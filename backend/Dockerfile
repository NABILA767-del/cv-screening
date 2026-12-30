FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src ./src

# Utilisateur non-root
RUN mkdir -p /app/data && useradd --create-home appuser && chown -R appuser /app
USER appuser

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')" || exit 1

# La clé API et les clés LLM sont fournies à l'exécution (--env-file), jamais dans l'image.
CMD ["uvicorn", "cvscreen.api:app", "--host", "0.0.0.0", "--port", "8000"]
