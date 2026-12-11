# ADR-014 · Walmart como segunda cadena, con fines académicos

- **Fecha:** 2026-12-09 · **Estado:** aceptada (decisión del equipo) · **Modifica:** ADR-001
- **Contexto:** La revisión de los sitios candidatos (términos de uso y `robots.txt`) encontró que los
  términos de Walmart, Paiz y Maxi Despensa (mismo grupo, mismo texto) prohíben la extracción
  automatizada, aunque su `robots.txt` no bloquea la API de catálogo. PriceSmart bloquea
  scrapers en `robots.txt` y La Bodegona no tiene catálogo en línea. Solo quedaba La Torre, y
  la spec de F10 y la propuesta de valor exigen al menos 2 cadenas de grupos distintos.
- **Opciones:**
  - A) Solo La Torre: no hay comparación entre cadenas y F04 pierde sentido.
  - B) Pedir permiso a Walmart: no llega a tiempo para el viernes.
  - C) Usar Walmart como proyecto académico, sin uso comercial, con la misma recolección
    mínima que La Torre.
- **Decisión:** C. El equipo decidió usar Walmart porque es un proyecto educativo que no se
  usará en el mercado.
- **Por qué:** Sin una segunda cadena no se demuestra el producto. Con C, el impacto sobre el
  sitio es mínimo: una corrida al día, ~60 solicitudes con 2 s de pausa (unos 2 minutos), solo
  la API pública de catálogo (ninguna ruta prohibida por `robots.txt`), User-Agent que nos
  identifica y enlaza el repo, y nada de rotar IP, User-Agent ni cabeceras.
- **Consecuencias:**
  - Se cumple "2 cadenas de grupos distintos". En la primera corrida (2026-12-09) hubo 662
    productos con el mismo EAN en ambas cadenas, que F04 empareja de forma exacta.
  - Las fotografías de `db/datos/` del repo público incluyen precios y nombres de productos de
    Walmart. Es información pública de catálogo, pero sus términos prohíben "reproducir,
    distribuir, publicar" su contenido. Se acepta ese riesgo por ser un proyecto académico.
  - **Respuesta para el jurado** a "¿es legal scrapear?": "Revisamos términos y `robots.txt` de
    cada sitio. La Torre lo permite. Walmart no lo permite en sus términos; lo usamos solo
    porque es una demo académica, sin uso comercial, con una consulta al día. En producción
    pediríamos permiso o un convenio de datos".
  - Si Walmart bloquea (429 o 403), la demo usa las fotografías y el log lo muestra. No se
    intenta evadir el bloqueo.
  - Al terminar el hackathon se apaga el job `job-canasta-recolectar` (junto con el resto de
    la infraestructura).
