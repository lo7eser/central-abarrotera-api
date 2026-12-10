from flask import Flask, request, jsonify
import mysql.connector
from mysql.connector import Error
from decimal import Decimal
import os

app = Flask(__name__)

def get_connection():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "central_abarrotera"),
    )

def json_error(message, status):
    return jsonify({"ok": False, "mensaje": message}), status

def row_to_dict(cursor, row):
    result = {}
    for key, value in zip(cursor.column_names, row):
        if isinstance(value, Decimal):
            value = float(value)
        if hasattr(value, "isoformat"):
            value = value.isoformat()
        result[key] = value
    return result

@app.get("/api/health")
def health():
    return jsonify({"ok": True, "servicio": "API Central Abarrotera", "estado": "activo"})

@app.get("/api/productos")
def listar_productos():
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""SELECT id, nombre, marca, categoria, presentacion, precio, existencias
                       FROM productos ORDER BY id""")
        rows = [row_to_dict(cur, r) for r in cur.fetchall()]
        return jsonify({"ok": True, "total": len(rows), "productos": rows})
    except Error as e:
        return json_error("No fue posible consultar los productos.", 500)
    finally:
        try: cur.close(); conn.close()
        except: pass

@app.get("/api/productos/<int:producto_id>")
def detalle_producto(producto_id):
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""SELECT id, nombre, marca, categoria, presentacion, precio, existencias
                       FROM productos WHERE id=%s""", (producto_id,))
        row = cur.fetchone()
        if not row:
            return json_error("Producto no encontrado.", 404)
        return jsonify({"ok": True, "producto": row_to_dict(cur, row)})
    except Error:
        return json_error("No fue posible consultar el producto.", 500)
    finally:
        try: cur.close(); conn.close()
        except: pass

@app.get("/api/productos/<int:producto_id>/existencias")
def existencias_producto(producto_id):
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT id, nombre, existencias FROM productos WHERE id=%s", (producto_id,))
        row = cur.fetchone()
        if not row:
            return json_error("Producto no encontrado.", 404)
        return jsonify({"ok": True, "producto": row})
    except Error:
        return json_error("No fue posible consultar las existencias.", 500)
    finally:
        try: cur.close(); conn.close()
        except: pass

@app.post("/api/productos")
def crear_producto():
    data = request.get_json(silent=True) or {}
    required = ("nombre", "categoria", "presentacion", "precio", "existencias")
    missing = [k for k in required if k not in data]
    if missing:
        return json_error("Faltan campos obligatorios: " + ", ".join(missing), 400)
    try:
        precio = float(data["precio"])
        existencias = int(data["existencias"])
        if precio < 0 or existencias < 0:
            return json_error("Precio y existencias deben ser valores no negativos.", 400)
    except (TypeError, ValueError):
        return json_error("Precio o existencias tienen un formato inválido.", 400)
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""INSERT INTO productos
          (nombre, marca, categoria, presentacion, precio, existencias)
          VALUES (%s,%s,%s,%s,%s,%s)""",
          (data["nombre"], data.get("marca"), data["categoria"], data["presentacion"], precio, existencias))
        conn.commit()
        new_id = cur.lastrowid
        return jsonify({"ok": True, "mensaje": "Producto creado.", "id": new_id}), 201
    except Error:
        return json_error("No fue posible crear el producto.", 500)
    finally:
        try: cur.close(); conn.close()
        except: pass

@app.put("/api/productos/<int:producto_id>")
def actualizar_producto(producto_id):
    data = request.get_json(silent=True) or {}
    required = ("nombre", "categoria", "presentacion", "precio", "existencias")
    if any(k not in data for k in required):
        return json_error("PUT requiere nombre, categoria, presentacion, precio y existencias.", 400)
    try:
        precio, existencias = float(data["precio"]), int(data["existencias"])
        if precio < 0 or existencias < 0:
            return json_error("Precio y existencias deben ser valores no negativos.", 400)
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""UPDATE productos SET nombre=%s, marca=%s, categoria=%s,
          presentacion=%s, precio=%s, existencias=%s WHERE id=%s""",
          (data["nombre"], data.get("marca"), data["categoria"], data["presentacion"],
           precio, existencias, producto_id))
        conn.commit()
        if cur.rowcount == 0:
            cur.execute("SELECT id FROM productos WHERE id=%s", (producto_id,))
            if not cur.fetchone():
                return json_error("Producto no encontrado.", 404)
        return jsonify({"ok": True, "mensaje": "Producto actualizado.", "id": producto_id})
    except (TypeError, ValueError):
        return json_error("Precio o existencias tienen un formato inválido.", 400)
    except Error:
        return json_error("No fue posible actualizar el producto.", 500)
    finally:
        try: cur.close(); conn.close()
        except: pass

@app.delete("/api/productos/<int:producto_id>")
def eliminar_producto(producto_id):
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("DELETE FROM productos WHERE id=%s", (producto_id,))
        conn.commit()
        if cur.rowcount == 0:
            return json_error("Producto no encontrado.", 404)
        return jsonify({"ok": True, "mensaje": "Producto eliminado.", "id": producto_id})
    except Error:
        return json_error("No fue posible eliminar el producto. Verifique si está asociado a pedidos.", 409)
    finally:
        try: cur.close(); conn.close()
        except: pass

@app.post("/api/pedidos")
def crear_pedido():
    data = request.get_json(silent=True) or {}
    cliente = data.get("cliente")
    items = data.get("productos")
    if not cliente or not isinstance(items, list) or not items:
        return json_error("Se requiere cliente y una lista no vacía de productos.", 400)
    conn = None
    try:
        conn = get_connection()
        conn.start_transaction()
        cur = conn.cursor(dictionary=True)
        total = 0.0
        validated = []
        for item in items:
            try:
                pid, cantidad = int(item["producto_id"]), int(item["cantidad"])
                if cantidad <= 0: raise ValueError()
            except (KeyError, TypeError, ValueError):
                conn.rollback()
                return json_error("Cada artículo requiere producto_id y cantidad entera mayor que cero.", 400)
            cur.execute("SELECT id, nombre, precio, existencias FROM productos WHERE id=%s FOR UPDATE", (pid,))
            product = cur.fetchone()
            if not product:
                conn.rollback()
                return json_error(f"El producto {pid} no existe.", 404)
            if product["existencias"] < cantidad:
                conn.rollback()
                return json_error(f"Existencias insuficientes para {product['nombre']}.", 409)
            subtotal = float(product["precio"]) * cantidad
            total += subtotal
            validated.append((pid, cantidad, subtotal))
        cur.execute("INSERT INTO pedidos (cliente, estado, total) VALUES (%s,'RECIBIDO',%s)", (cliente, total))
        pedido_id = cur.lastrowid
        for pid, cantidad, subtotal in validated:
            cur.execute("""INSERT INTO pedido_detalle (pedido_id, producto_id, cantidad, subtotal)
                           VALUES (%s,%s,%s,%s)""", (pedido_id, pid, cantidad, subtotal))
            cur.execute("UPDATE productos SET existencias=existencias-%s WHERE id=%s", (cantidad, pid))
        conn.commit()
        return jsonify({"ok": True, "mensaje": "Pedido registrado.", "pedido_id": pedido_id,
                        "estado": "RECIBIDO", "total": round(total, 2)}), 201
    except Error:
        if conn: conn.rollback()
        return json_error("No fue posible registrar el pedido.", 500)
    finally:
        try: cur.close(); conn.close()
        except: pass

@app.get("/api/pedidos/<int:pedido_id>")
def consultar_pedido(pedido_id):
    try:
        conn = get_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT id, cliente, estado, total, fecha_creacion FROM pedidos WHERE id=%s", (pedido_id,))
        pedido = cur.fetchone()
        if not pedido:
            return json_error("Pedido no encontrado.", 404)
        if pedido.get("fecha_creacion"):
            pedido["fecha_creacion"] = pedido["fecha_creacion"].isoformat()
        cur.execute("""SELECT d.producto_id, p.nombre, d.cantidad, d.subtotal
                       FROM pedido_detalle d JOIN productos p ON p.id=d.producto_id
                       WHERE d.pedido_id=%s""", (pedido_id,))
        pedido["productos"] = cur.fetchall()
        for item in pedido["productos"]:
            item["subtotal"] = float(item["subtotal"])
        pedido["total"] = float(pedido["total"])
        return jsonify({"ok": True, "pedido": pedido})
    except Error:
        return json_error("No fue posible consultar el pedido.", 500)
    finally:
        try: cur.close(); conn.close()
        except: pass

@app.patch("/api/pedidos/<int:pedido_id>")
def modificar_pedido(pedido_id):
    data = request.get_json(silent=True) or {}
    nuevo_estado = data.get("estado")
    if nuevo_estado not in ("RECIBIDO", "EN_PREPARACION", "LISTO", "CANCELADO"):
        return json_error("Estado no válido.", 400)
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT estado FROM pedidos WHERE id=%s", (pedido_id,))
        row = cur.fetchone()
        if not row:
            return json_error("Pedido no encontrado.", 404)
        if row[0] in ("LISTO", "CANCELADO"):
            return json_error("El pedido ya no admite modificaciones.", 409)
        cur.execute("UPDATE pedidos SET estado=%s WHERE id=%s", (nuevo_estado, pedido_id))
        conn.commit()
        return jsonify({"ok": True, "mensaje": "Estado del pedido actualizado.",
                        "pedido_id": pedido_id, "estado": nuevo_estado})
    except Error:
        return json_error("No fue posible modificar el pedido.", 500)
    finally:
        try: cur.close(); conn.close()
        except: pass

@app.delete("/api/pedidos/<int:pedido_id>")
def cancelar_pedido(pedido_id):
    # Se conserva el historial: DELETE solicita cancelación lógica, no borrado físico.
    return modificar_pedido_delete(pedido_id)

def modificar_pedido_delete(pedido_id):
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT estado FROM pedidos WHERE id=%s", (pedido_id,))
        row = cur.fetchone()
        if not row:
            return json_error("Pedido no encontrado.", 404)
        if row[0] in ("LISTO", "CANCELADO"):
            return json_error("El pedido ya no puede cancelarse.", 409)
        cur.execute("UPDATE pedidos SET estado='CANCELADO' WHERE id=%s", (pedido_id,))
        conn.commit()
        return jsonify({"ok": True, "mensaje": "Solicitud de cancelación registrada; se conserva el historial.",
                        "pedido_id": pedido_id, "estado": "CANCELADO"})
    except Error:
        return json_error("No fue posible cancelar el pedido.", 500)
    finally:
        try: cur.close(); conn.close()
        except: pass

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
