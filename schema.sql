CREATE DATABASE IF NOT EXISTS central_abarrotera
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE central_abarrotera;

CREATE TABLE IF NOT EXISTS productos (
  id INT AUTO_INCREMENT PRIMARY KEY,
  nombre VARCHAR(120) NOT NULL,
  marca VARCHAR(80),
  categoria VARCHAR(80) NOT NULL,
  presentacion VARCHAR(80) NOT NULL,
  precio DECIMAL(10,2) NOT NULL,
  existencias INT NOT NULL DEFAULT 0,
  CHECK (precio >= 0),
  CHECK (existencias >= 0)
);

CREATE TABLE IF NOT EXISTS pedidos (
  id INT AUTO_INCREMENT PRIMARY KEY,
  cliente VARCHAR(150) NOT NULL,
  estado ENUM('RECIBIDO','EN_PREPARACION','LISTO','CANCELADO') NOT NULL DEFAULT 'RECIBIDO',
  total DECIMAL(12,2) NOT NULL,
  fecha_creacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS pedido_detalle (
  id INT AUTO_INCREMENT PRIMARY KEY,
  pedido_id INT NOT NULL,
  producto_id INT NOT NULL,
  cantidad INT NOT NULL,
  subtotal DECIMAL(12,2) NOT NULL,
  CONSTRAINT fk_detalle_pedido FOREIGN KEY (pedido_id) REFERENCES pedidos(id),
  CONSTRAINT fk_detalle_producto FOREIGN KEY (producto_id) REFERENCES productos(id),
  CHECK (cantidad > 0)
);

INSERT INTO productos (nombre, marca, categoria, presentacion, precio, existencias)
SELECT 'Arroz', 'Verde Valle', 'Abarrotes', 'Bolsa 1 kg', 28.50, 40
WHERE NOT EXISTS (SELECT 1 FROM productos WHERE nombre='Arroz' AND marca='Verde Valle');

INSERT INTO productos (nombre, marca, categoria, presentacion, precio, existencias)
SELECT 'Aceite vegetal', 'Nutrioli', 'Abarrotes', 'Botella 1 L', 42.00, 25
WHERE NOT EXISTS (SELECT 1 FROM productos WHERE nombre='Aceite vegetal' AND marca='Nutrioli');

INSERT INTO productos (nombre, marca, categoria, presentacion, precio, existencias)
SELECT 'Detergente', 'Roma', 'Limpieza', 'Bolsa 1 kg', 31.00, 30
WHERE NOT EXISTS (SELECT 1 FROM productos WHERE nombre='Detergente' AND marca='Roma');
