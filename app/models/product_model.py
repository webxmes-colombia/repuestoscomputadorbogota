"""Consultas de persistencia para el catálogo de productos."""
from models.database import conexion
from models.domain import Producto


def listar_activos() -> list[Producto]:
    with conexion() as con, con.cursor() as cur:
        cur.execute("SELECT * FROM productos WHERE activo = 1")
        return [Producto.desde_fila(fila) for fila in cur.fetchall()]


def obtener_activo(producto_id: int) -> Producto | None:
    with conexion() as con, con.cursor() as cur:
        cur.execute("SELECT * FROM productos WHERE id = %s AND activo = 1", (producto_id,))
        fila = cur.fetchone()
    return Producto.desde_fila(fila) if fila else None


def listar_para_dashboard() -> list[dict]:
    with conexion() as con, con.cursor() as cur:
        cur.execute("SELECT * FROM productos WHERE activo = 1 ORDER BY nombre")
        filas = cur.fetchall()
    return [Producto.desde_fila(fila).a_dict() for fila in filas]


def crear(datos: dict) -> dict:
    with conexion() as con, con.cursor() as cur:
        cur.execute(
            "INSERT INTO productos (referencia, nombre, categoria, descripcion, comentarios, precio, stock, imagen_url, "
            "tipo_producto, marca, pantalla_pulgadas, ram_gb, tipo_instalacion, retroiluminacion, compatibilidad) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            tuple(datos[campo] for campo in (
                "referencia", "nombre", "categoria", "descripcion", "comentarios", "precio", "stock", "imagen_url",
                "tipo_producto", "marca", "pantalla_pulgadas", "ram_gb",
                "tipo_instalacion", "retroiluminacion", "compatibilidad",
            )),
        )
        producto_id = cur.lastrowid
        cur.execute(
            "SELECT id, referencia, nombre, categoria, descripcion, comentarios, precio, stock, imagen_url, "
            "tipo_producto, marca, pantalla_pulgadas, ram_gb, tipo_instalacion, retroiluminacion, compatibilidad "
            "FROM productos WHERE id = %s",
            (producto_id,),
        )
        producto = cur.fetchone()
    return {
        **producto,
        "precio": int(producto["precio"]),
        "pantalla_pulgadas": float(producto["pantalla_pulgadas"]) if producto["pantalla_pulgadas"] is not None else None,
    }


def actualizar(producto_id: int, datos: dict) -> dict | None:
    with conexion() as con, con.cursor() as cur:
        cur.execute(
            "UPDATE productos SET referencia = %s, nombre = %s, categoria = %s, descripcion = %s, comentarios = %s, "
            "precio = %s, stock = %s, imagen_url = %s, tipo_producto = %s, marca = %s, pantalla_pulgadas = %s, ram_gb = %s, "
            "tipo_instalacion = %s, retroiluminacion = %s, compatibilidad = %s "
            "WHERE id = %s AND activo = 1",
            tuple(datos[campo] for campo in (
                "referencia", "nombre", "categoria", "descripcion", "comentarios", "precio", "stock", "imagen_url",
                "tipo_producto", "marca", "pantalla_pulgadas", "ram_gb",
                "tipo_instalacion", "retroiluminacion", "compatibilidad",
            )) + (producto_id,),
        )
        if cur.rowcount == 0:
            cur.execute("SELECT id FROM productos WHERE id = %s AND activo = 1", (producto_id,))
            if not cur.fetchone():
                return None
        cur.execute(
            "SELECT id, referencia, nombre, categoria, descripcion, comentarios, precio, stock, imagen_url, "
            "tipo_producto, marca, pantalla_pulgadas, ram_gb, tipo_instalacion, retroiluminacion, compatibilidad "
            "FROM productos WHERE id = %s AND activo = 1",
            (producto_id,),
        )
        producto = cur.fetchone()
    return {
        **producto,
        "precio": int(producto["precio"]),
        "pantalla_pulgadas": float(producto["pantalla_pulgadas"]) if producto["pantalla_pulgadas"] is not None else None,
    }


def desactivar(producto_id: int) -> bool:
    with conexion() as con, con.cursor() as cur:
        cur.execute("UPDATE productos SET activo = 0 WHERE id = %s AND activo = 1", (producto_id,))
        return cur.rowcount > 0
