// Solo para desarrollo (npm run dev). En el contenedor, docker-entrypoint.sh reescribe este
// archivo con API_URL y MODO_DATOS del entorno.
window.CONFIG = { API_URL: "http://localhost:8000", MODO_DATOS: "ejemplos" };
