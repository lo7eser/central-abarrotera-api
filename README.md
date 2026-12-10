# Etapa 3 – Servicio web REST (Python + Flask + MySQL)

## Requisitos
- Python 3.10 o superior
- MySQL 8
- Postman

## Instalación
1. Crear un entorno virtual:
   `python -m venv venv`
2. Activarlo en Windows PowerShell:
   `.\venv\Scripts\Activate.ps1`
3. Instalar dependencias:
   `pip install -r requirements.txt`
4. Ejecutar `schema.sql` en MySQL Workbench.
5. Configurar variables de entorno en PowerShell (ajusta la contraseña):
   `$env:DB_HOST="localhost"`
   `$env:DB_PORT="3306"`
   `$env:DB_USER="root"`
   `$env:DB_PASSWORD="TU_CONTRASEÑA"`
   `$env:DB_NAME="central_abarrotera"`
6. Iniciar el servicio:
   `python app.py`
7. Dirección local: `http://127.0.0.1:5000`

## Endpoints principales
- GET `/api/health`
- GET `/api/productos`
- GET `/api/productos/1`
- GET `/api/productos/1/existencias`
- POST `/api/productos`
- PUT `/api/productos/1`
- DELETE `/api/productos/1`
- POST `/api/pedidos`
- GET `/api/pedidos/1`
- PATCH `/api/pedidos/1`
- DELETE `/api/pedidos/1` (cancelación lógica)

## JSON para crear producto
{
  "nombre": "Frijol negro",
  "marca": "La Sierra",
  "categoria": "Abarrotes",
  "presentacion": "Bolsa 1 kg",
  "precio": 36.5,
  "existencias": 50
}

## JSON para actualizar producto (PUT)
{
  "nombre": "Frijol negro",
  "marca": "La Sierra",
  "categoria": "Abarrotes",
  "presentacion": "Bolsa 900 g",
  "precio": 34.9,
  "existencias": 45
}

## JSON para registrar pedido
{
  "cliente": "Abarrotes El Centro",
  "productos": [
    {"producto_id": 1, "cantidad": 2},
    {"producto_id": 2, "cantidad": 1}
  ]
}

## JSON para modificar estado de pedido
{"estado": "EN_PREPARACION"}

## Configuración común en Postman
- Header: `Content-Type: application/json` para POST, PUT y PATCH.
- Para GET y DELETE no se requiere Body.
- No se incluye autenticación en este prototipo académico. Antes de producción deben añadirse tokens, roles y HTTPS, como se especificó en la etapa 2.

## Secuencia sugerida de pruebas
1. GET health → 200.
2. GET productos → 200.
3. POST productos → 201; guardar el ID devuelto.
4. GET producto recién creado → 200.
5. PUT producto → 200.
6. POST pedido → 201; guardar `pedido_id`.
7. GET pedido → 200.
8. PATCH pedido a EN_PREPARACION → 200.
9. DELETE pedido → 200 y estado CANCELADO.
10. Enviar POST producto con campos incompletos → 400.
11. Consultar un ID inexistente → 404.

## Consideraciones
- El endpoint DELETE de pedidos realiza cancelación lógica y conserva el historial comercial.
- El endpoint DELETE de productos elimina físicamente el registro si no está relacionado con un pedido.
- El código es una base funcional académica; para producción deben añadirse autenticación/autorización, HTTPS, paginación, migraciones, pruebas automatizadas y registro estructurado.
