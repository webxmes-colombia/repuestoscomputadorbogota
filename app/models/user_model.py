"""Consultas de persistencia para las cuentas de acceso."""
from models.database import conexion


def buscar_activo_por_correo(correo: str) -> dict | None:
    with conexion() as con, con.cursor() as cur:
        cur.execute(
            "SELECT u.id, u.nombre, u.correo, u.password_hash, u.rol_id, r.nombre AS rol "
            "FROM usuarios u JOIN roles r ON r.id = u.rol_id "
            "WHERE u.correo = %s AND u.activo = 1",
            (correo,),
        )
        return cur.fetchone()


def buscar_activo_por_id(usuario_id: int) -> dict | None:
    with conexion() as con, con.cursor() as cur:
        cur.execute(
            "SELECT u.id, u.nombre, u.correo, u.rol_id, r.nombre AS rol "
            "FROM usuarios u JOIN roles r ON r.id = u.rol_id "
            "WHERE u.id = %s AND u.activo = 1",
            (usuario_id,),
        )
        return cur.fetchone()
