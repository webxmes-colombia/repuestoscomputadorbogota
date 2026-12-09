"""Preparación y envío servidor a servidor de facturas al proveedor configurado."""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from models.database import conexion


def emitir_factura(pedido_id: int, datos, items: list, total: int) -> dict:
    """Envía un payload genérico al endpoint configurado; sin endpoint queda pendiente."""
    endpoint = os.getenv("INVOICE_API_URL", "").strip()
    token = os.getenv("INVOICE_API_TOKEN", "").strip()
    if not endpoint:
        return {"estado": "pendiente", "mensaje": "Falta configurar el proveedor de facturación."}

    payload = {
        "referencia": f"PED-{pedido_id}",
        "moneda": "COP",
        "cliente": {
            "nombre": datos.cliente,
            "tipo_documento": datos.tipo_documento,
            "numero_documento": datos.numero_documento,
            "email": datos.email,
            "telefono": datos.telefono,
            "direccion": datos.direccion,
            "ciudad": datos.ciudad,
            "departamento": datos.departamento,
        },
        "items": [
            {
                "descripcion": item.producto.nombre,
                "cantidad": item.cantidad,
                "precio_unitario": int(item.producto.precio.monto),
            }
            for item in items
        ],
        "total": total,
        "metodo_pago": datos.metodo_pago,
    }
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = Request(endpoint, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"), headers=headers)
    try:
        with urlopen(request, timeout=20) as response:
            try:
                respuesta = json.loads(response.read().decode("utf-8") or "{}")
            except ValueError:
                respuesta = {}
            if not isinstance(respuesta, dict):
                respuesta = {}
            estado = "enviada"
            api_id = respuesta.get("id") or respuesta.get("invoice_id") or respuesta.get("numero")
            mensaje = "Solicitud aceptada por el proveedor."
    except HTTPError as error:
        estado, api_id = "error", None
        mensaje = f"El proveedor respondió HTTP {error.code}."
    except (URLError, TimeoutError, ValueError):
        estado, api_id = "error", None
        mensaje = "No fue posible comunicarse con el proveedor de facturación."

    with conexion() as con, con.cursor() as cur:
        cur.execute(
            "UPDATE pedidos SET factura_estado = %s, factura_api_id = %s WHERE id = %s",
            (estado, str(api_id)[:100] if api_id is not None else None, pedido_id),
        )
    return {"estado": estado, "mensaje": mensaje, "api_id": api_id}
