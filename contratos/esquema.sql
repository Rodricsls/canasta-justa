-- Contrato de base de datos · Canasta Justa · v1.2 (2026-12-08; v1.2 agrega productos.ean y metodo 'ean', ADR-013)
-- Dueño de la implementación: carril Backend e IA (db/esquema.sql en el repo de código).
-- El worker (Nube y datos) escribe en cadenas, productos y precios; la api escribe el resto.
-- Cambios: solo mediante ADR del orquestador, avisando a los tres carriles.

CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- Cadenas de supermercados
CREATE TABLE IF NOT EXISTS cadenas (
    id                  text PRIMARY KEY,            -- 'walmart', 'latorre', ...
    nombre              text NOT NULL,
    grupo_empresarial   text NOT NULL,
    url                 text NOT NULL
);

-- Producto tal como lo vende una cadena (lo escribe el worker)
CREATE TABLE IF NOT EXISTS productos (
    id                  bigserial PRIMARY KEY,
    cadena_id           text NOT NULL REFERENCES cadenas(id),
    sku_cadena          text NOT NULL,               -- código del producto en la cadena
    ean                 text,                        -- código de barras (EAN/GTIN) si la cadena lo publica (ADR-013)
    nombre              text NOT NULL,
    marca               text,
    categoria           text NOT NULL CHECK (categoria IN ('abarrotes', 'limpieza', 'cuidado_personal')),
    presentacion        text,                        -- texto original: "946 ml", "4 rollos"
    cantidad_medida     numeric(12,3),               -- 946
    unidad_medida       text CHECK (unidad_medida IN ('ml', 'g', 'unidad', 'rollo', 'hoja', 'metro')),
    url                 text,
    imagen_url          text,
    embedding           vector(384),                 -- lo calcula la api (comando emparejar)
    activo              boolean NOT NULL DEFAULT true,
    actualizado_en      timestamptz NOT NULL DEFAULT now(),
    UNIQUE (cadena_id, sku_cadena)
);
CREATE INDEX IF NOT EXISTS productos_nombre_trgm ON productos USING gin (nombre gin_trgm_ops);
CREATE INDEX IF NOT EXISTS productos_embedding ON productos USING hnsw (embedding vector_cosine_ops);
-- v1.2: bases creadas con v1 (CREATE TABLE IF NOT EXISTS no agrega columnas)
ALTER TABLE productos ADD COLUMN IF NOT EXISTS ean text;
CREATE INDEX IF NOT EXISTS productos_ean ON productos (ean) WHERE ean IS NOT NULL;

-- Historial de precios: una fila por producto y fecha (lo escribe el worker; idempotente)
CREATE TABLE IF NOT EXISTS precios (
    producto_id         bigint NOT NULL REFERENCES productos(id) ON DELETE CASCADE,
    fecha               date NOT NULL,
    precio              numeric(10,2) NOT NULL CHECK (precio >= 0),   -- precio de venta en Q
    precio_regular      numeric(10,2) CHECK (precio_regular >= 0),    -- antes del descuento, si lo hay
    disponible          boolean NOT NULL DEFAULT true,
    PRIMARY KEY (producto_id, fecha)
);

-- Grupo: el mismo producto (marca y presentación) en distintas cadenas (lo escribe la api)
CREATE TABLE IF NOT EXISTS grupos (
    id                  bigserial PRIMARY KEY,
    nombre              text NOT NULL,               -- nombre canónico para mostrar
    marca               text,
    categoria           text NOT NULL,
    cantidad_medida     numeric(12,3),
    unidad_medida       text,
    embedding           vector(384)
);
CREATE INDEX IF NOT EXISTS grupos_embedding ON grupos USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS grupos_nombre_trgm ON grupos USING gin (nombre gin_trgm_ops);

CREATE TABLE IF NOT EXISTS producto_grupo (
    producto_id         bigint PRIMARY KEY REFERENCES productos(id) ON DELETE CASCADE,
    grupo_id            bigint NOT NULL REFERENCES grupos(id) ON DELETE CASCADE,
    confianza           numeric(4,3) NOT NULL CHECK (confianza BETWEEN 0 AND 1),
    metodo              text NOT NULL CHECK (metodo IN ('ean', 'llm', 'texto', 'manual')),
    creado_en           timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS producto_grupo_grupo ON producto_grupo (grupo_id);
-- v1.2: amplía el CHECK de metodo en bases creadas con v1
ALTER TABLE producto_grupo DROP CONSTRAINT IF EXISTS producto_grupo_metodo_check;
ALTER TABLE producto_grupo ADD CONSTRAINT producto_grupo_metodo_check
    CHECK (metodo IN ('ean', 'llm', 'texto', 'manual'));

-- Canastas guardadas (enlace privado = UUID aleatorio)
CREATE TABLE IF NOT EXISTS canastas (
    id                  uuid PRIMARY KEY,
    nombre              text NOT NULL CHECK (length(nombre) BETWEEN 1 AND 80),
    excluir_cadenas     text[] NOT NULL DEFAULT '{}',
    creada_en           timestamptz NOT NULL DEFAULT now(),
    actualizada_en      timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS canasta_items (
    id                  bigserial PRIMARY KEY,
    canasta_id          uuid NOT NULL REFERENCES canastas(id) ON DELETE CASCADE,
    grupo_id            bigint NOT NULL REFERENCES grupos(id),
    cantidad            integer NOT NULL CHECK (cantidad BETWEEN 1 AND 99),
    UNIQUE (canasta_id, grupo_id)
);
-- Máximo 50 items por canasta: se valida en la api.

-- Una cotización por canasta y día (la escribe el comando recotizar)
CREATE TABLE IF NOT EXISTS cotizaciones_canasta (
    id                  bigserial PRIMARY KEY,
    canasta_id          uuid NOT NULL REFERENCES canastas(id) ON DELETE CASCADE,
    fecha               date NOT NULL,
    resultado           jsonb NOT NULL,              -- mismo esquema que Cotizacion en openapi.yaml
    UNIQUE (canasta_id, fecha)
);

CREATE TABLE IF NOT EXISTS avisos (
    id                  bigserial PRIMARY KEY,
    canasta_id          uuid NOT NULL REFERENCES canastas(id) ON DELETE CASCADE,
    fecha               date NOT NULL,
    tipo                text NOT NULL CHECK (tipo IN ('cambio_tienda', 'variacion_total', 'no_disponible')),
    mensaje             text NOT NULL,
    datos               jsonb NOT NULL DEFAULT '{}',
    leido               boolean NOT NULL DEFAULT false,
    UNIQUE (canasta_id, fecha, tipo)
);

-- Reportes de datos incorrectos (opcional, sin moderación)
CREATE TABLE IF NOT EXISTS reportes (
    id                  bigserial PRIMARY KEY,
    tipo                text NOT NULL CHECK (tipo IN ('precio', 'emparejamiento')),
    grupo_id            bigint REFERENCES grupos(id) ON DELETE SET NULL,
    cadena_id           text REFERENCES cadenas(id),
    comentario          text CHECK (length(comentario) <= 500),
    creado_en           timestamptz NOT NULL DEFAULT now()
);
