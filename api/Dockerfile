# Imagen de la api (carril Backend e IA). Se construye desde la raíz del repo
# (docker build -f api/Dockerfile .) para incluir db/esquema.sql. También ejecuta:
#   python -m app.comandos migrar | emparejar | recotizar
FROM python:3.12.16-slim-trixie

# Parches de seguridad del sistema base (Trivy bloquea CVEs HIGH/CRITICAL con arreglo)
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY api/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Embeddings locales (ADR-005): PyTorch CPU + sentence-transformers y el modelo dentro de la
# imagen, para no descargar nada al arrancar. Si EMBEDDINGS_MODEL cambia en ejecución sin
# reconstruir, el modelo no estará y la búsqueda sigue solo con texto.
ARG EMBEDDINGS_MODEL=intfloat/multilingual-e5-small
ENV HF_HOME=/app/modelos
COPY api/requirements-ia.txt .
RUN pip install --no-cache-dir -r requirements-ia.txt \
 && python -c "from sentence_transformers import SentenceTransformer as S; S('${EMBEDDINGS_MODEL}')"
ENV HF_HUB_OFFLINE=1

COPY api/app/ app/
COPY db/esquema.sql esquema.sql
ENV PYTHONUNBUFFERED=1

RUN useradd --create-home --uid 10001 app
USER app
EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request as u; u.urlopen('http://localhost:8000/health', timeout=4)" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
