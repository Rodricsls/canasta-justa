# Imagen del front (carril Frontend). Esqueleto: sirve web/public con nginx.
# Quien tome el carril elige el framework (ADR-007) y agrega aquí una etapa de build
# que deje los estáticos en /usr/share/nginx/html. Puerto 8080 y config.js no cambian.
FROM nginx:1.27.5-alpine

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY public/ /usr/share/nginx/html/
COPY docker-entrypoint.sh /docker-entrypoint-canasta.sh
RUN chmod +x /docker-entrypoint-canasta.sh

EXPOSE 8080
ENTRYPOINT ["/docker-entrypoint-canasta.sh"]
