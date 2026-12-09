"""Conexión a MySQL con PyMySQL."""
import os
import time
from contextlib import contextmanager

import pymysql
from pymysql.cursors import DictCursor

CONFIG = dict(
    host=os.getenv("DB_HOST", "db"),
    port=int(os.getenv("DB_PORT", "3306")),
    user=os.getenv("DB_USER", "tienda"),
    password=os.getenv("DB_PASSWORD", "tienda123"),
    database=os.getenv("DB_NAME", "tienda_db"),
    charset="utf8mb4",
    cursorclass=DictCursor,
)


def _conectar(reintentos: int = 10):
    for _ in range(reintentos):
        try:
            return pymysql.connect(**CONFIG)
        except pymysql.err.OperationalError:
            time.sleep(2)
    raise RuntimeError("No se pudo conectar a MySQL")


@contextmanager
def conexion():
    """Abre una conexión; hace commit si todo sale bien y rollback si hay error."""
    con = _conectar()
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()
