"""Controlador HTTP del catálogo, carrito, checkout y laboratorio."""
from fastapi import APIRouter, HTTPException

from models.domain import Carrito, Dinero, Portatil, Producto, ProductoGeneral, Teclado
from models.meta_model import CLASES, demo_operadores, demo_reflexion, inspeccionar_clase, inspeccionar_objeto
from models.order_model import crear_pedido
from models.invoice_model import emitir_factura
from models.payment_model import ejemplos_metodos_pago, obtener_metodo_pago
from models.product_model import listar_activos, obtener_activo
from models.schemas import Checkout, ProductoRef

router = APIRouter(tags=["Tienda"])
CARRITOS: dict[str, Carrito] = {}
UMBRAL_DESCUENTO = Dinero(300_000)
PORCENTAJE_DESCUENTO = 0.10


def obtener_carrito(sid: str) -> Carrito:
    if sid not in CARRITOS:
        CARRITOS[sid] = Carrito(sid)
    return CARRITOS[sid]


def resumen_carrito(carrito: Carrito) -> dict:
    subtotal = carrito()
    descuento = PORCENTAJE_DESCUENTO if subtotal >= UMBRAL_DESCUENTO else 0
    total = carrito(descuento)
    return {
        "sid": carrito.sid,
        "items": [item.a_dict() for item in carrito],
        "unidades": len(carrito),
        "subtotal": int(subtotal.monto),
        "descuento_pct": int(descuento * 100),
        "descuento_monto": int((subtotal - total).monto),
        "total": int(total.monto),
        "meta": {
            "str": str(carrito),
            "repr": repr(carrito),
            "len": len(carrito),
            "call": str(total),
            "iter": [str(item) for item in carrito],
        },
    }


@router.get("/api/productos")
def listar_productos(ordenar_por: str = "nombre", descendente: bool = False):
    if ordenar_por not in Producto.CAMPOS_PUBLICOS:
        raise HTTPException(400, f"No se puede ordenar por '{ordenar_por}'")
    productos = listar_activos()
    productos.sort(key=lambda producto: getattr(producto, ordenar_por), reverse=descendente)
    return [producto.a_dict() for producto in productos]


@router.get("/api/carrito/{sid}")
def ver_carrito(sid: str):
    return resumen_carrito(obtener_carrito(sid))


@router.post("/api/carrito/{sid}/agregar")
def agregar(sid: str, datos: ProductoRef):
    carrito = obtener_carrito(sid)
    producto = obtener_activo(datos.producto_id)
    if not producto:
        raise HTTPException(404, "Producto no encontrado")
    try:
        carrito += producto
    except ValueError as error:
        raise HTTPException(409, str(error))
    return resumen_carrito(carrito)


@router.post("/api/carrito/{sid}/restar")
def restar(sid: str, datos: ProductoRef):
    carrito = obtener_carrito(sid)
    if datos.producto_id not in carrito:
        raise HTTPException(404, "Ese producto no está en el carrito")
    carrito -= carrito[datos.producto_id].producto
    return resumen_carrito(carrito)


@router.delete("/api/carrito/{sid}/producto/{producto_id}")
def quitar(sid: str, producto_id: int):
    return resumen_carrito(obtener_carrito(sid).quitar(producto_id))


@router.delete("/api/carrito/{sid}")
def vaciar(sid: str):
    return resumen_carrito(obtener_carrito(sid).vaciar())


@router.post("/api/carrito/{sid}/checkout")
def finalizar_compra(sid: str, datos: Checkout):
    carrito = obtener_carrito(sid)
    if not carrito:
        raise HTTPException(400, "El carrito está vacío")
    resumen = resumen_carrito(carrito)
    try:
        metodo_pago = obtener_metodo_pago(datos.metodo_pago)
    except ValueError as error:
        raise HTTPException(422, str(error))
    try:
        pedido_id = crear_pedido(datos.cliente, datos.email, resumen["total"], datos, list(carrito))
    except ValueError as error:
        raise HTTPException(409, str(error))
    factura = emitir_factura(pedido_id, datos, list(carrito), resumen["total"])
    carrito.vaciar()
    return {
        "pedido_id": pedido_id,
        "total": resumen["total"],
        "metodo_pago": metodo_pago.nombre,
        "instrucciones_pago": metodo_pago.instrucciones_pago(resumen["total"]),
        "factura": factura,
    }


@router.get("/api/meta/operadores")
def laboratorio_operadores():
    return demo_operadores()


@router.get("/api/meta/polimorfismo")
def laboratorio_polimorfismo():
    productos = listar_activos()
    portatil = next((producto for producto in productos if isinstance(producto, Portatil)), None)
    teclado = next((producto for producto in productos if isinstance(producto, Teclado)), None)
    producto_general = next((producto for producto in productos if isinstance(producto, ProductoGeneral)), None)
    muestra = [producto for producto in (producto_general, portatil, teclado) if producto is not None]
    ejemplos = [
        {
            "clase": type(producto).__name__,
            "metodo": "ficha()",
            "resultado": producto.ficha(),
        }
        for producto in muestra
    ]
    return {
        "explicacion": "Producto define el contrato abstracto ficha(); ProductoGeneral, Portatil y Teclado lo implementan con sus propios datos.",
        "ejemplos": ejemplos,
    }


@router.get("/api/meta/pagos")
def laboratorio_abstraccion_pagos():
    return {
        "explicacion": "MetodoPago define instrucciones_pago(total); cada método concreto implementa su propia respuesta.",
        "ejemplos": ejemplos_metodos_pago(350_000),
    }


@router.get("/api/meta/reflexion/{producto_id}")
def laboratorio_reflexion(producto_id: int, atributo: str = "nombre"):
    if atributo not in Producto.CAMPOS_PUBLICOS:
        raise HTTPException(400, f"Atributo no permitido: {atributo}")
    producto = obtener_activo(producto_id)
    if not producto:
        raise HTTPException(404, "Producto no encontrado")
    return {"producto": str(producto), "pasos": demo_reflexion(producto, atributo)}


@router.get("/api/meta/introspeccion")
def laboratorio_introspeccion(sid: str | None = None):
    objetos = []
    productos = listar_activos()
    if productos:
        objetos.append({"nombre": "producto", **inspeccionar_objeto(productos[0])})
    if sid and sid in CARRITOS:
        objetos.append({"nombre": "carrito", **inspeccionar_objeto(CARRITOS[sid])})
    return {"clases": [inspeccionar_clase(clase) for clase in CLASES], "objetos": objetos}
