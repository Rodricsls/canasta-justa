-- Datos de prueba propios del carril Backend (F01). Ids altos para no chocar con datos reales.
-- Sin BEGIN/COMMIT: las pruebas los cargan dentro de una transacción que se revierte.
-- En local también se pueden cargar a mano (ver guía de F01).

INSERT INTO cadenas (id, nombre, grupo_empresarial, url) VALUES
    ('walmart', 'Walmart', 'Walmart de México y Centroamérica', 'https://www.walmart.com.gt'),
    ('latorre', 'La Torre', 'Unisuper', 'https://www.latorre.com.gt')
ON CONFLICT (id) DO NOTHING;

INSERT INTO grupos (id, nombre, marca, categoria, cantidad_medida, unidad_medida) VALUES
    (9001, 'Leche entera La Vaquita 1 L', 'La Vaquita', 'abarrotes', 1000, 'ml'),
    (9002, 'Papel higiénico Scott 4 rollos', 'Scott', 'cuidado_personal', 4, 'rollo'),
    (9003, 'Jabón de baño Protex 110 g', 'Protex', 'cuidado_personal', 110, 'g'),
    (9004, 'Aceite de girasol Dorado 750 ml', 'Dorado', 'abarrotes', 750, 'ml')
ON CONFLICT (id) DO NOTHING;

INSERT INTO productos (id, cadena_id, sku_cadena, ean, nombre, marca, categoria, presentacion,
                       cantidad_medida, unidad_medida, url, imagen_url, activo) VALUES
    (90011, 'walmart', 'prueba-90011', '7400000000011', 'Leche Entera La Vaquita 1000 ml', 'La Vaquita', 'abarrotes', '1000 ml', 1000, 'ml', 'https://www.walmart.com.gt/prueba-90011/p', 'https://ejemplo.invalid/90011.jpg', true),
    (90021, 'latorre', 'prueba-90021', '7400000000011', 'La Vaquita leche entera 1L', 'La Vaquita', 'abarrotes', '1L', 1000, 'ml', 'https://www.latorre.com.gt/prueba-90021/p', NULL, true),
    (90019, 'walmart', 'prueba-90019', NULL, 'Leche La Vaquita descontinuada 1 L', 'La Vaquita', 'abarrotes', '1 L', 1000, 'ml', NULL, NULL, false),
    (90012, 'walmart', 'prueba-90012', NULL, 'Papel Higiénico Scott Cuidado Completo 4 Rollos', 'Scott', 'cuidado_personal', '4 Rollos', 4, 'rollo', NULL, NULL, true),
    (90022, 'latorre', 'prueba-90022', NULL, 'Scott papel higienico 4 unidades', 'Scott', 'cuidado_personal', '4 unidades', 4, 'rollo', NULL, NULL, true),
    (90013, 'walmart', 'prueba-90013', NULL, 'Jabón de Baño Protex Avena 110 g', 'Protex', 'cuidado_personal', '110 g', 110, 'g', NULL, NULL, true),
    (90023, 'latorre', 'prueba-90023', NULL, 'Protex jabón avena 110g', 'Protex', 'cuidado_personal', '110g', 110, 'g', NULL, NULL, true),
    (90014, 'walmart', 'prueba-90014', NULL, 'Aceite Girasol Dorado 750ml', 'Dorado', 'abarrotes', '750ml', 750, 'ml', NULL, NULL, true),
    (90024, 'latorre', 'prueba-90024', NULL, 'Aceite Dorado girasol 750 ml', 'Dorado', 'abarrotes', '750 ml', 750, 'ml', NULL, NULL, true)
ON CONFLICT (id) DO NOTHING;

INSERT INTO producto_grupo (producto_id, grupo_id, confianza, metodo) VALUES
    (90011, 9001, 1.000, 'ean'), (90021, 9001, 1.000, 'ean'), (90019, 9001, 0.900, 'llm'),
    (90012, 9002, 0.950, 'llm'), (90022, 9002, 0.950, 'llm'),
    (90013, 9003, 0.950, 'llm'), (90023, 9003, 0.950, 'llm'),
    (90014, 9004, 0.950, 'llm'), (90024, 9004, 0.950, 'llm')
ON CONFLICT (producto_id) DO NOTHING;

INSERT INTO precios (producto_id, fecha, precio, precio_regular, disponible) VALUES
    (90011, '2026-12-07', 13.95, NULL, true),
    (90011, '2026-12-08', 13.50, 13.95, true),
    (90021, '2026-12-07', 12.95, NULL, true),
    (90021, '2026-12-08', 12.95, NULL, true),
    (90019, '2026-12-08', 9.99, NULL, true),
    (90012, '2026-12-08', 24.90, NULL, true),
    (90022, '2026-12-08', 23.50, NULL, true),
    (90013, '2026-12-08', 8.75, NULL, true),
    (90023, '2026-12-08', 8.50, NULL, true),
    (90014, '2026-12-08', 22.90, NULL, true),
    (90024, '2026-12-07', 21.50, NULL, true),
    (90024, '2026-12-08', 21.50, NULL, false)
ON CONFLICT (producto_id, fecha) DO NOTHING;
