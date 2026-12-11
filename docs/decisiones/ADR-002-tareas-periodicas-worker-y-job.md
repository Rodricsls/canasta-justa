# ADR-002 · Tareas periódicas: worker + Container Apps Job

- **Fecha:** 2026-12-07 · **Estado:** aceptada (ronda 2)
- **Contexto:** Cada día hay que recolectar precios, emparejar productos nuevos y recotizar canastas guardadas.
- **Opciones:** A) Worker con job programado. B) Airflow. C) Planificador dentro de la API.
- **Decisión:** A. El job diario corre primero la imagen worker (scrapers) y después la imagen api con los comandos emparejar y recotizar. En local, los mismos comandos con docker compose run.
- **Por qué:** Airflow agrega 4 contenedores y no se despliega fácil en Azure; un planificador en la API mezcla responsabilidades. Separar recolección (worker) de lógica (api) mantiene los carriles independientes.
- **Consecuencias:** Airflow no se usa; se justifica en la presentación como decisión de simplicidad.
