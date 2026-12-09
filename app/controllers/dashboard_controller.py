"""Controlador HTTP para el dashboard y el CRUD del catálogo."""
from fastapi import APIRouter, Depends, HTTPException
from pymysql.err import IntegrityError

from controllers.auth_controller import usuario_actual
from models.dashboard_model import obtener_resumen
from models.product_model import actualizar, crear, desactivar, listar_para_dashboard
from models.schemas import ProductoGestion

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])
ROLES_GESTION = {"vendedor", "administrador", "superusuario"}


def exigir_gestion(usuario: dict) -> None:
    if usuario["rol"] not in ROLES_GESTION:
        raise HTTPException(403, "Tu cuenta no tiene permiso para gestionar el panel")


def datos_producto(datos: ProductoGestion) -> dict:
    if not datos.referencia.strip() or not datos.nombre.strip() or not datos.categoria.strip():
        raise HTTPException(422, "Referencia, nombre y categoría son obligatorios")
    if not datos.imagen_url.strip().startswith("/uploads/products/"):
        raise HTTPException(422, "Carga la imagen del producto desde el formulario")
    if datos.tipo_producto == "portatil" and (
        not (datos.marca or "").strip()
        or datos.pantalla_pulgadas is None
        or datos.ram_gb is None
    ):
        raise HTTPException(422, "Para un portátil indica marca, tamaño de pantalla y memoria RAM")
    if datos.tipo_producto == "teclado":
        if datos.tipo_instalacion is None:
            raise HTTPException(422, "Selecciona el tipo de instalación: grapado o sobreponer")
        if datos.retroiluminacion is None:
            raise HTTPException(422, "Indica si el teclado tiene retroiluminación")
        if not (datos.compatibilidad or "").strip():
            raise HTTPException(422, "Escribe al menos un equipo o modelo compatible")
    return {
        "referencia": datos.referencia.strip(),
        "nombre": datos.nombre.strip(),
        "categoria": datos.categoria.strip(),
        "descripcion": datos.descripcion.strip(),
        "comentarios": datos.comentarios.strip(),
        "precio": datos.precio,
        "stock": datos.stock,
        "imagen_url": datos.imagen_url.strip(),
        "tipo_producto": datos.tipo_producto,
        "marca": datos.marca.strip() if datos.marca else None,
        "pantalla_pulgadas": datos.pantalla_pulgadas if datos.tipo_producto == "portatil" else None,
        "ram_gb": datos.ram_gb if datos.tipo_producto == "portatil" else None,
        "tipo_instalacion": datos.tipo_instalacion if datos.tipo_producto == "teclado" else None,
        "retroiluminacion": datos.retroiluminacion if datos.tipo_producto == "teclado" else None,
        "compatibilidad": datos.compatibilidad.strip() if datos.tipo_producto == "teclado" and datos.compatibilidad else None,
    }


@router.get("/resumen")
def resumen_dashboard(usuario: dict = Depends(usuario_actual)):
    exigir_gestion(usuario)
    return {"usuario": {"nombre": usuario["nombre"], "correo": usuario["correo"], "rol": usuario["rol"]}, **obtener_resumen()}


@router.get("/productos")
def productos_dashboard(usuario: dict = Depends(usuario_actual)):
    exigir_gestion(usuario)
    return listar_para_dashboard()


@router.post("/productos", status_code=201)
def crear_producto_dashboard(datos: ProductoGestion, usuario: dict = Depends(usuario_actual)):
    exigir_gestion(usuario)
    try:
        return crear(datos_producto(datos))
    except IntegrityError as error:
        if error.args and error.args[0] == 1062:
            raise HTTPException(409, "Ya existe un producto con esa referencia")
        raise


@router.put("/productos/{producto_id}")
def actualizar_producto_dashboard(
    producto_id: int,
    datos: ProductoGestion,
    usuario: dict = Depends(usuario_actual),
):
    exigir_gestion(usuario)
    try:
        producto = actualizar(producto_id, datos_producto(datos))
    except IntegrityError as error:
        if error.args and error.args[0] == 1062:
            raise HTTPException(409, "Ya existe otro producto con esa referencia")
        raise
    if not producto:
        raise HTTPException(404, "Producto no encontrado")
    return producto


@router.delete("/productos/{producto_id}")
def desactivar_producto_dashboard(producto_id: int, usuario: dict = Depends(usuario_actual)):
    exigir_gestion(usuario)
    if not desactivar(producto_id):
        raise HTTPException(404, "Producto no encontrado")
    return {"ok": True, "producto_id": producto_id}
