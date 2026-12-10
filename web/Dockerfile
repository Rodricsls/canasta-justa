# Imagen del front (carril Frontend, F07). React + Vite (ADR-007).
# Etapa 1: instala, corre las pruebas y construye los estáticos.
FROM node:22-alpine AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY . .
RUN npm test && npm run build

# Etapa 2: nginx sirve los estáticos en el puerto 8080. config.js se genera al arrancar.
FROM nginx:1.30.8-alpine

# Parches de seguridad del sistema base (Trivy bloquea CVEs HIGH/CRITICAL con arreglo)
RUN apk upgrade --no-cache

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist/ /usr/share/nginx/html/
COPY docker-entrypoint.sh /docker-entrypoint-canasta.sh
RUN chmod +x /docker-entrypoint-canasta.sh

EXPOSE 8080
ENTRYPOINT ["/docker-entrypoint-canasta.sh"]
