-- Esquema único de la tienda: tablas, índices y datos iniciales.
-- Docker ejecuta este archivo al crear un volumen MySQL nuevo.
SET NAMES utf8mb4;
USE tienda_db;

CREATE TABLE IF NOT EXISTS productos (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    referencia  VARCHAR(40)   NOT NULL UNIQUE,
    nombre      VARCHAR(100)  NOT NULL,
    categoria   VARCHAR(50)   NOT NULL,
    descripcion VARCHAR(255)  NOT NULL DEFAULT '',
    comentarios VARCHAR(500)  NOT NULL DEFAULT '',
    precio      DECIMAL(12,0) NOT NULL,
    stock       INT           NOT NULL DEFAULT 0,
    imagen_url  VARCHAR(255)  NOT NULL DEFAULT '',
    tipo_producto VARCHAR(20) NOT NULL DEFAULT 'producto',
    marca       VARCHAR(60)   NULL,
    pantalla_pulgadas DECIMAL(4,1) NULL,
    ram_gb      SMALLINT UNSIGNED NULL,
    tipo_instalacion VARCHAR(20) NULL,
    retroiluminacion TINYINT(1) NULL,
    compatibilidad VARCHAR(255) NULL,
    activo      TINYINT(1)    NOT NULL DEFAULT 1,
    creado_en   TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Roles disponibles para las cuentas de acceso.
CREATE TABLE IF NOT EXISTS roles (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    nombre      VARCHAR(30) NOT NULL UNIQUE,
    descripcion VARCHAR(255) NOT NULL
);

INSERT IGNORE INTO roles (nombre, descripcion) VALUES
    ('cliente', 'Compra productos y consulta sus propios pedidos'),
    ('vendedor', 'Gestiona productos, existencias y pedidos'),
    ('administrador', 'Administra promociones, cuentas y la tienda'),
    ('superusuario', 'Acceso total y configuración del sistema');

-- Permisos atómicos que el backend comprobará en cada operación protegida.
CREATE TABLE IF NOT EXISTS permisos (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    codigo      VARCHAR(80) NOT NULL UNIQUE,
    descripcion VARCHAR(255) NOT NULL
);

CREATE TABLE IF NOT EXISTS rol_permisos (
    rol_id     INT NOT NULL,
    permiso_id INT NOT NULL,
    PRIMARY KEY (rol_id, permiso_id),
    CONSTRAINT fk_rol_permisos_rol FOREIGN KEY (rol_id) REFERENCES roles(id),
    CONSTRAINT fk_rol_permisos_permiso FOREIGN KEY (permiso_id) REFERENCES permisos(id)
);

INSERT IGNORE INTO permisos (codigo, descripcion) VALUES
    ('catalogo.leer', 'Consultar el catálogo de productos'),
    ('pedidos.crear', 'Crear pedidos'),
    ('pedidos.leer_propios', 'Consultar los pedidos propios');

INSERT IGNORE INTO rol_permisos (rol_id, permiso_id)
SELECT r.id, p.id FROM roles r CROSS JOIN permisos p
WHERE r.nombre = 'cliente'
  AND p.codigo IN ('catalogo.leer', 'pedidos.crear', 'pedidos.leer_propios');

-- Cuentas de acceso: el servidor solo almacena el hash de la contraseña.
CREATE TABLE IF NOT EXISTS usuarios (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    nombre          VARCHAR(100) NOT NULL,
    correo          VARCHAR(120) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,
    rol_id          INT NOT NULL,
    activo          TINYINT(1) NOT NULL DEFAULT 1,
    creado_en       TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_usuarios_roles FOREIGN KEY (rol_id) REFERENCES roles(id)
);

-- Cuenta administrativa inicial (hash scrypt compatible con Werkzeug).
INSERT INTO usuarios (nombre, correo, password_hash, rol_id, activo)
SELECT
    'Cesar A Martinez',
    'admin@empresa.com',
    'scrypt:32768:8:1$C5TOPxqNXD5rGbIL$443bb11d941697e17337af318c6acfb97c519719a5fd5d5203e2203c6e549745cdd08945dff0da7d6bcc96cbee084cba80800facb3489f259d3ca02162923428',
    r.id,
    TRUE
FROM roles AS r
WHERE r.nombre = 'superusuario'
  AND NOT EXISTS (
      SELECT 1 FROM usuarios WHERE correo = 'admin@empresa.com'
  );

CREATE TABLE IF NOT EXISTS pedidos (
    id        INT AUTO_INCREMENT PRIMARY KEY,
    cliente   VARCHAR(100)  NOT NULL,
    email     VARCHAR(120)  NOT NULL,
    total     DECIMAL(14,0) NOT NULL,
    metodo_pago VARCHAR(30) NOT NULL DEFAULT 'nequi',
    tipo_documento VARCHAR(15) NOT NULL DEFAULT 'CC',
    numero_documento VARCHAR(30) NOT NULL DEFAULT '',
    telefono VARCHAR(30) NOT NULL DEFAULT '',
    direccion VARCHAR(180) NOT NULL DEFAULT '',
    ciudad VARCHAR(80) NOT NULL DEFAULT '',
    departamento VARCHAR(80) NOT NULL DEFAULT '',
    factura_estado VARCHAR(20) NOT NULL DEFAULT 'pendiente',
    factura_api_id VARCHAR(100) NULL,
    creado_en TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS pedido_items (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    pedido_id       INT           NOT NULL,
    producto_id     INT           NOT NULL,
    cantidad        INT           NOT NULL,
    precio_unitario DECIMAL(12,0) NOT NULL,
    FOREIGN KEY (pedido_id)   REFERENCES pedidos(id),
    FOREIGN KEY (producto_id) REFERENCES productos(id)
);

INSERT INTO productos (referencia, nombre, categoria, descripcion, precio, stock, tipo_producto, marca, pantalla_pulgadas, ram_gb) VALUES
('PROD-000001', 'Laptop Pro 14"',        'Computación',    'Pantalla 14", 16 GB RAM, SSD 512 GB',       1299000,  8, 'portatil', 'Lenovo', 14, 16),
('PROD-000002', 'Monitor 4K 27"',        'Computación',    'Panel IPS, 60 Hz, HDMI y USB-C',              429900, 12, 'producto', NULL, NULL, NULL),
('PROD-000003', 'Tablet 10"',            'Computación',    'Pantalla de 10", 128 GB, lápiz compatible', 379000, 10, 'producto', NULL, NULL, NULL),
('PROD-000004', 'Teclado mecánico',       'Accesorios',     'Switches rojos, retroiluminado, layout ES',   89900, 25, 'producto', NULL, NULL, NULL),
('PROD-000005', 'Mouse inalámbrico',      'Accesorios',     'Ergonómico, 2.4 GHz y Bluetooth',             39500, 40, 'producto', NULL, NULL, NULL),
('PROD-000006', 'Cámara web HD',          'Accesorios',     '1080p, micrófono integrado, enfoque fijo',    59900, 30, 'producto', NULL, NULL, NULL),
('PROD-000007', 'Audífonos Bluetooth',    'Audio',          'Cancelación de ruido, 30 h de batería',      149000, 18, 'producto', NULL, NULL, NULL),
('PROD-000008', 'Parlante portátil',      'Audio',          'Resistente al agua, 12 h de batería',         79900, 22, 'producto', NULL, NULL, NULL),
('PROD-000009', 'Smartwatch Fit',         'Wearables',      'GPS, ritmo cardíaco y 7 días de batería',    199000, 15, 'producto', NULL, NULL, NULL),
('PROD-000010', 'Consola retro',          'Gaming',         'Incluye 2 controles y 500 juegos clásicos',  249000,  6, 'producto', NULL, NULL, NULL),
('PROD-000011', 'Disco SSD 1 TB',         'Almacenamiento', 'NVMe, lectura de hasta 3500 MB/s',            99000, 35, 'producto', NULL, NULL, NULL),
('PROD-000012', 'Router WiFi 6',          'Redes',          'Doble banda, 4 antenas, cobertura de 150 m²',119000, 14, 'producto', NULL, NULL, NULL);

INSERT INTO productos (referencia, nombre, categoria, descripcion, precio, stock, tipo_producto, tipo_instalacion, retroiluminacion, compatibilidad)
VALUES ('PROD-000013', 'Teclado gamer RGB', 'Accesorios', 'Teclado mecánico con iluminación RGB', 159000, 12, 'teclado', 'sobreponer', TRUE, 'PC Windows, macOS y Linux');

INSERT INTO pedidos (cliente, email, total) VALUES
('Ana Gómez',   'ana@correo.com',    168900),
('Carlos Ruiz', 'carlos@correo.com', 149000);

INSERT INTO pedido_items (pedido_id, producto_id, cantidad, precio_unitario) VALUES
(1, 4, 1, 89900),
(1, 5, 2, 39500),
(2, 7, 1, 149000);
