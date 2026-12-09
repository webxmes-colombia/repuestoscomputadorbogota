"""Consultas agregadas para el panel de gestión."""
from models.database import conexion


def obtener_resumen() -> dict:
    with conexion() as con, con.cursor() as cur:
        cur.execute(
            "SELECT COUNT(*) AS productos, COALESCE(SUM(stock), 0) AS unidades, "
            "COALESCE(SUM(stock <= 8), 0) AS stock_bajo "
            "FROM productos WHERE activo = 1"
        )
        inventario = cur.fetchone()
        cur.execute("SELECT COUNT(*) AS pedidos, COALESCE(SUM(total), 0) AS ventas FROM pedidos")
        ventas = cur.fetchone()
        cur.execute(
            "SELECT id, cliente, email, total, metodo_pago, creado_en FROM pedidos "
            "ORDER BY creado_en DESC, id DESC LIMIT 6"
        )
        pedidos = cur.fetchall()
    return {
        "inventario": inventario,
        "ventas": {"pedidos": ventas["pedidos"], "total": int(ventas["ventas"])},
        "pedidos_recientes": [
            {**pedido, "total": int(pedido["total"]), "creado_en": pedido["creado_en"].isoformat()}
            for pedido in pedidos
        ],
    }
