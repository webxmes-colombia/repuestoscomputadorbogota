"""Utilidades de introspección y reflexión (lo que se muestra en el laboratorio)."""
import inspect

from models.domain import Carrito, Dinero, ItemCarrito, Portatil, Producto, ProductoGeneral, Teclado
from models.payment_model import MetodoPago, PagoDaviplata, PagoNequi

CLASES = (Dinero, Producto, ProductoGeneral, Portatil, Teclado, ItemCarrito, Carrito, MetodoPago, PagoNequi, PagoDaviplata)


# ── INTROSPECCIÓN: mirar la estructura de una clase u objeto ──────────
def inspeccionar_clase(clase) -> dict:
    magicos = sorted(
        nombre
        for nombre, valor in vars(clase).items()
        if nombre.startswith("__") and nombre.endswith("__") and inspect.isfunction(valor)
    )
    publicos = {
        nombre: str(inspect.signature(funcion))
        for nombre, funcion in inspect.getmembers(clase, inspect.isroutine)
        if not nombre.startswith("_")
    }
    propiedades = [n for n, _ in inspect.getmembers(clase, lambda x: isinstance(x, property))]
    return {
        "clase": clase.__name__,
        "doc": inspect.getdoc(clase) or "",
        "hereda_de": [base.__name__ for base in clase.__mro__[1:]],
        "init": str(inspect.signature(clase.__init__)),
        "metodos_magicos": magicos,
        "metodos_publicos": publicos,
        "propiedades": propiedades,
    }


def inspeccionar_objeto(obj) -> dict:
    return {
        "tipo": type(obj).__name__,
        "atributos": {k: repr(v)[:90] for k, v in getattr(obj, "__dict__", {}).items()},
        "es_iterable": hasattr(obj, "__iter__"),
        "es_callable": callable(obj),
        "tiene_len": hasattr(obj, "__len__"),
    }


# ── REFLEXIÓN: leer, preguntar y crear atributos en tiempo de ejecución ──
def demo_reflexion(producto: Producto, atributo: str) -> list[dict]:
    pasos = []

    def paso(codigo, resultado):
        pasos.append({"codigo": codigo, "resultado": resultado})

    paso(f"hasattr(p, '{atributo}')", hasattr(producto, atributo))
    paso(f"getattr(p, '{atributo}')", str(getattr(producto, atributo)))
    paso("hasattr(p, 'oferta')", hasattr(producto, "oferta"))
    setattr(producto, "oferta", True)
    paso("setattr(p, 'oferta', True)", "atributo creado mientras el programa corre")
    paso("hasattr(p, 'oferta')", hasattr(producto, "oferta"))
    paso("vars(p)", {k: str(v) for k, v in vars(producto).items()})
    return pasos


# ── SOBRECARGA DE OPERADORES: casos listos para mostrar ───────────────
def demo_operadores() -> list[dict]:
    a, b = Dinero(10_000), Dinero(5_500)
    precios = [Dinero(19_990), Dinero(5_000), Dinero(7_010)]
    casos = [
        ("Dinero(10_000) + Dinero(5_500)", a + b),
        ("Dinero(10_000) - Dinero(5_500)", a - b),
        ("Dinero(10_000) * 3               # __mul__", a * 3),
        ("3 * Dinero(10_000)               # __rmul__", 3 * a),
        ("Dinero(10_000) < Dinero(5_500)   # __lt__", a < b),
        ("Dinero(10_000) >= Dinero(5_500)  # total_ordering", a >= b),
        ("sum([19_990, 5_000, 7_010])      # __radd__", sum(precios)),
        ("max([19_990, 5_000, 7_010])      # __lt__", max(precios)),
        ("carrito += producto             # __iadd__", "agrega 1 unidad al carrito"),
        ("carrito -= producto             # __isub__", "quita 1 unidad del carrito"),
    ]
    return [{"codigo": c, "resultado": str(r)} for c, r in casos]
