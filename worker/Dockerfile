# Imagen del worker (carril Nube y datos): solo recolecta precios (F10).
FROM python:3.12.16-slim-trixie

# Parches de seguridad del sistema base (Trivy bloquea CVEs HIGH/CRITICAL con arreglo)
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY worker/ worker/
ENV PYTHONUNBUFFERED=1

RUN useradd --create-home --uid 10001 app
USER app

CMD ["python", "-m", "worker"]
