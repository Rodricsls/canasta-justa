# Imagen del front (carril Frontend). Esqueleto: sirve web/public con nginx.
# Quien tome el carril elige el framework (ADR-007) y agrega aquí una etapa de build
# que deje los estáticos en /usr/share/nginx/html. Puerto 8080 y config.js no cambian.
FROM nginx:1.30.8-alpine

# Parches de seguridad del sistema base (Trivy bloquea CVEs HIGH/CRITICAL con arreglo)
RUN apk upgrade --no-cache

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY public/ /usr/share/nginx/html/
COPY docker-entrypoint.sh /docker-entrypoint-canasta.sh
RUN chmod +x /docker-entrypoint-canasta.sh

EXPOSE 8080
ENTRYPOINT ["/docker-entrypoint-canasta.sh"]
