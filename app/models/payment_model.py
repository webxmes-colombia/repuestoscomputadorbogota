"""Abstracción de los métodos de pago disponibles en la tienda.

Estos métodos indican cómo coordinar pagos móviles; no procesan transacciones reales.
"""
from abc import ABC, abstractmethod

from models.domain import Dinero


class MetodoPago(ABC):
    codigo: str
    nombre: str

    @abstractmethod
    def instrucciones_pago(self, total: int) -> str:
        """Devuelve las instrucciones específicas de este método de pago."""
        raise NotImplementedError


class PagoNequi(MetodoPago):
    codigo = "nequi"
    nombre = "Nequi"

    def instrucciones_pago(self, total: int) -> str:
        return f"Envía {Dinero(total)} por Nequi. La tienda confirmará el número de pago contigo."


class PagoDaviplata(MetodoPago):
    codigo = "daviplata"
    nombre = "Daviplata"

    def instrucciones_pago(self, total: int) -> str:
        return f"Envía {Dinero(total)} por Daviplata. La tienda confirmará el número de pago contigo."


def obtener_metodo_pago(codigo: str) -> MetodoPago:
    metodos = {
        PagoNequi.codigo: PagoNequi,
        PagoDaviplata.codigo: PagoDaviplata,
    }
    clase = metodos.get(codigo)
    if not clase:
        raise ValueError("Método de pago no válido")
    return clase()


def ejemplos_metodos_pago(total: int) -> list[dict]:
    """Muestra el mismo contrato aplicado por dos implementaciones concretas."""
    metodos = (PagoNequi(), PagoDaviplata())
    return [
        {
            "clase": type(metodo).__name__,
            "metodo": "instrucciones_pago(total)",
            "resultado": metodo.instrucciones_pago(total),
        }
        for metodo in metodos
    ]
