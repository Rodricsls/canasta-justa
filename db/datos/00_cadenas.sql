-- Datos iniciales (carril Nube y datos). Las fotografías de precios del scraper (F10) se
-- agregan aquí como 10_precios_AAAA-MM-DD.sql, en orden de fecha.
INSERT INTO cadenas (id, nombre, grupo_empresarial, url) VALUES
    ('walmart', 'Walmart', 'Walmart de México y Centroamérica', 'https://www.walmart.com.gt'),
    ('latorre', 'La Torre', 'Unisuper', 'https://www.latorre.com.gt')
ON CONFLICT (id) DO NOTHING;
