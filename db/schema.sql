-- Esquema relacional normalizado para el sistema Viajes Aventura (SQLite 3)
-- Todas las consultas de la aplicacion deben usar parametros (?) sin concatenacion.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS usuarios (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre_usuario      TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    nombre_completo     TEXT    NOT NULL,
    rol                 TEXT    NOT NULL CHECK (rol IN ('administrador', 'cliente')),
    correo_indice       TEXT    NOT NULL UNIQUE,
    correo_cifrado      TEXT    NOT NULL,
    rut_cifrado         TEXT    NOT NULL,
    telefono_cifrado    TEXT    NOT NULL,
    contrasena_hash     TEXT    NOT NULL,
    atributo_rol        TEXT    NOT NULL DEFAULT '',
    activo              INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    intentos_fallidos   INTEGER NOT NULL DEFAULT 0 CHECK (intentos_fallidos >= 0),
    bloqueado_hasta     TEXT    DEFAULT NULL,
    creado_en           TEXT    NOT NULL
);

CREATE TABLE IF NOT EXISTS destinos (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre              TEXT    NOT NULL,
    pais                TEXT    NOT NULL,
    ciudad              TEXT    NOT NULL,
    descripcion         TEXT    NOT NULL,
    actividades         TEXT    NOT NULL,
    costo_base          INTEGER NOT NULL CHECK (costo_base > 0),
    activo              INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    creado_en           TEXT    NOT NULL,
    UNIQUE (nombre, pais, ciudad)
);

CREATE TABLE IF NOT EXISTS paquetes (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre              TEXT    NOT NULL UNIQUE,
    descripcion         TEXT    NOT NULL,
    fecha_inicio        TEXT    NOT NULL,
    fecha_fin           TEXT    NOT NULL,
    cupos_totales       INTEGER NOT NULL CHECK (cupos_totales > 0),
    cupos_disponibles   INTEGER NOT NULL CHECK (cupos_disponibles >= 0 AND cupos_disponibles <= cupos_totales),
    margen_agencia      INTEGER NOT NULL DEFAULT 0 CHECK (margen_agencia >= 0),
    politica_precio     TEXT    NOT NULL DEFAULT 'estandar'
                                CHECK (politica_precio IN ('estandar', 'temporada_alta', 'grupo')),
    activo              INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1)),
    creado_en           TEXT    NOT NULL,
    CHECK (fecha_fin >= fecha_inicio)
);

CREATE TABLE IF NOT EXISTS paquete_destinos (
    paquete_id          INTEGER NOT NULL,
    destino_id          INTEGER NOT NULL,
    orden               INTEGER NOT NULL DEFAULT 1 CHECK (orden > 0),
    PRIMARY KEY (paquete_id, destino_id),
    FOREIGN KEY (paquete_id) REFERENCES paquetes(id) ON DELETE CASCADE,
    FOREIGN KEY (destino_id) REFERENCES destinos(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS reservas (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo              TEXT    NOT NULL UNIQUE,
    cliente_id          INTEGER NOT NULL,
    paquete_id          INTEGER NOT NULL,
    cantidad_personas   INTEGER NOT NULL CHECK (cantidad_personas > 0),
    precio_unitario     INTEGER NOT NULL CHECK (precio_unitario > 0),
    precio_total        INTEGER NOT NULL CHECK (precio_total > 0),
    estado              TEXT    NOT NULL DEFAULT 'CONFIRMADA'
                                CHECK (estado IN ('CONFIRMADA', 'CANCELADA')),
    creada_en           TEXT    NOT NULL,
    cancelada_en        TEXT    DEFAULT NULL,
    FOREIGN KEY (cliente_id) REFERENCES usuarios(id) ON DELETE RESTRICT,
    FOREIGN KEY (paquete_id) REFERENCES paquetes(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS auditoria_seguridad (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    ocurrido_en         TEXT    NOT NULL,
    evento              TEXT    NOT NULL,
    actor               TEXT    NOT NULL,
    resultado           TEXT    NOT NULL CHECK (resultado IN ('OK', 'RECHAZADO', 'BLOQUEADO', 'ERROR')),
    detalle             TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_usuarios_correo_indice ON usuarios(correo_indice);
CREATE INDEX IF NOT EXISTS idx_destinos_activo        ON destinos(activo);
CREATE INDEX IF NOT EXISTS idx_paquetes_activo_fechas ON paquetes(activo, fecha_inicio);
CREATE INDEX IF NOT EXISTS idx_reservas_cliente       ON reservas(cliente_id, creada_en);
CREATE INDEX IF NOT EXISTS idx_reservas_paquete       ON reservas(paquete_id, estado);
CREATE INDEX IF NOT EXISTS idx_auditoria_fecha        ON auditoria_seguridad(ocurrido_en);
