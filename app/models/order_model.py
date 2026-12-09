"""Operaciones de persistencia para finalizar compras."""
from models.database import conexion


def crear_pedido(cliente: str, email: str, total: int, datos_facturacion, items: list) -> int:
    """Valida existencias y guarda cabecera e items dentro de una transacción."""
    with conexion() as con, con.cursor() as cur:
        for item in items:
            cur.execute("SELECT stock FROM productos WHERE id = %s FOR UPDATE", (item.producto.id,))
            fila = cur.fetchone()
            if not fila or fila["stock"] < item.cantidad:
                raise ValueError(f"Sin stock suficiente de {item.producto.nombre}")
        cur.execute(
            "INSERT INTO pedidos (cliente, email, total, metodo_pago, tipo_documento, numero_documento, "
            "telefono, direccion, ciudad, departamento) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (cliente, email, total, datos_facturacion.metodo_pago, datos_facturacion.tipo_documento,
             datos_facturacion.numero_documento, datos_facturacion.telefono, datos_facturacion.direccion,
             datos_facturacion.ciudad, datos_facturacion.departamento),
        )
        pedido_id = cur.lastrowid
        for item in items:
            cur.execute(
                "INSERT INTO pedido_items (pedido_id, producto_id, cantidad, precio_unitario) "
                "VALUES (%s, %s, %s, %s)",
                (pedido_id, item.producto.id, item.cantidad, item.producto.precio.monto),
            )
            cur.execute("UPDATE productos SET stock = stock - %s WHERE id = %s", (item.cantidad, item.producto.id))
    return pedido_id
