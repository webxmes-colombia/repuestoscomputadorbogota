"""Modelos de dominio de la tienda.

Aquí se aplican los conceptos de metaprogramación:
  - Sobrecarga de operadores .... Dinero (+, -, *, <, >=, sum, max)
  - Métodos mágicos ............. Producto, ItemCarrito y Carrito
  - Introspección ............... inspect.signature y vars() en Producto
  - Reflexión ................... getattr / hasattr / setattr (ver meta.py y main.py)
"""
import inspect
from abc import ABC, abstractmethod
from decimal import ROUND_HALF_UP, Decimal
from functools import total_ordering

_NUMEROS = (int, float, Decimal)


# ──────────────────────────────────────────────────────────────
# 1. SOBRECARGA DE OPERADORES
# ──────────────────────────────────────────────────────────────
@total_ordering  # a partir de __eq__ y __lt__ genera <=, >, >=
class Dinero:
    """Valor monetario que se puede sumar, restar, multiplicar y comparar."""

    __slots__ = ("monto",)

    def __init__(self, monto=0):
        self.monto = Decimal(str(monto)).quantize(Decimal("1"), rounding=ROUND_HALF_UP)

    # Dinero + Dinero  /  Dinero + número
    def __add__(self, otro):
        if isinstance(otro, Dinero):
            return Dinero(self.monto + otro.monto)
        if isinstance(otro, _NUMEROS):
            return Dinero(self.monto + Decimal(str(otro)))
        return NotImplemented

    # número + Dinero (también hace posible sum(lista_de_dinero), que empieza en 0)
    __radd__ = __add__

    def __sub__(self, otro):
        if isinstance(otro, Dinero):
            return Dinero(self.monto - otro.monto)
        return NotImplemented

    # Dinero * cantidad  /  cantidad * Dinero
    def __mul__(self, factor):
        if isinstance(factor, _NUMEROS):
            return Dinero(self.monto * Decimal(str(factor)))
        return NotImplemented

    __rmul__ = __mul__

    def __eq__(self, otro):
        if isinstance(otro, Dinero):
            return self.monto == otro.monto
        return NotImplemented

    def __lt__(self, otro):
        if isinstance(otro, Dinero):
            return self.monto < otro.monto
        return NotImplemented

    def __hash__(self):
        return hash(self.monto)

    def __float__(self):
        return float(self.monto)

    def __str__(self):
        return f"${self.monto:,.0f}".replace(",", ".")

    def __repr__(self):
        return f"Dinero({self.monto})"


# ──────────────────────────────────────────────────────────────
# 2. MÉTODOS MÁGICOS + INTROSPECCIÓN
# ──────────────────────────────────────────────────────────────
class Producto(ABC):
    CAMPOS_PUBLICOS = ("id", "referencia", "nombre", "categoria", "descripcion", "precio", "stock", "imagen_url")

    def __init__(
        self, id, referencia, nombre, categoria, precio, stock,
        imagen_url="", descripcion="", comentarios="", marca=""
    ):
        self.id = id
        self.referencia = referencia
        self.nombre = nombre
        self.categoria = categoria
        self.descripcion = descripcion
        self.precio = Dinero(precio)
        self.stock = stock
        self.imagen_url = imagen_url
        self.comentarios = comentarios
        self.marca = marca or ""
        self.tipo_producto = "producto"

    @abstractmethod
    def ficha(self) -> str:
        """Contrato: cada tipo concreto de producto define su propia ficha."""
        raise NotImplementedError

    @classmethod
    def desde_fila(cls, fila: dict):
        """Construye la clase adecuada desde MySQL usando introspección."""
        clases = {"portatil": Portatil, "teclado": Teclado}
        clase = clases.get(fila.get("tipo_producto"), ProductoGeneral)
        parametros = inspect.signature(clase.__init__).parameters
        datos = {k: v for k, v in fila.items() if k in parametros}
        return clase(**datos)

    def a_dict(self):
        """INTROSPECCIÓN: vars(self) devuelve los atributos de la instancia."""
        datos = {
            k: int(v.monto) if isinstance(v, Dinero) else float(v) if isinstance(v, Decimal) else v
            for k, v in vars(self).items()
        }
        datos["ficha"] = self.ficha()
        return datos

    def __str__(self):
        return f"{self.nombre} ({self.categoria}) - {self.precio}"

    def __repr__(self):
        return f"Producto(id={self.id!r}, referencia={self.referencia!r}, nombre={self.nombre!r}, precio={self.precio!r})"

    def __eq__(self, otro):
        return isinstance(otro, Producto) and self.id == otro.id

    def __hash__(self):
        return hash(self.id)

class ProductoGeneral(Producto):
    """Producto concreto para artículos que no tienen una especialización propia."""

    def ficha(self) -> str:
        return f"{self.referencia} · {self.nombre} · {self.categoria}"


class Portatil(Producto):
    """Producto especializado que añade marca y especificaciones de portátil."""

    def __init__(
        self, id, referencia, nombre, categoria, precio, stock,
        marca, pantalla_pulgadas, ram_gb,
        imagen_url="", descripcion="", comentarios=""
    ):
        super().__init__(id, referencia, nombre, categoria, precio, stock, imagen_url, descripcion, comentarios, marca)
        self.tipo_producto = "portatil"
        self.marca = marca or ""
        self.pantalla_pulgadas = pantalla_pulgadas
        self.ram_gb = ram_gb

    def ficha(self):
        pantalla = f'{self.pantalla_pulgadas:g}"' if self.pantalla_pulgadas is not None else "pantalla sin especificar"
        ram = f"{self.ram_gb} GB RAM" if self.ram_gb is not None else "RAM sin especificar"
        return f"{self.referencia} · {self.marca} {self.nombre} · {pantalla} · {ram}"


class Teclado(Producto):
    """Producto especializado con montaje, iluminación y compatibilidad."""

    def __init__(
        self, id, referencia, nombre, categoria, precio, stock,
        tipo_instalacion, retroiluminacion, compatibilidad,
        imagen_url="", descripcion="", comentarios="", marca=""
    ):
        super().__init__(id, referencia, nombre, categoria, precio, stock, imagen_url, descripcion, comentarios, marca)
        self.tipo_producto = "teclado"
        self.tipo_instalacion = tipo_instalacion or "sobreponer"
        self.retroiluminacion = bool(retroiluminacion)
        self.compatibilidad = compatibilidad or "No especificada"

    def ficha(self):
        luz = "con retroiluminación" if self.retroiluminacion else "sin retroiluminación"
        return (
            f"{self.referencia} · {self.nombre} · montaje {self.tipo_instalacion} · {luz} "
            f"· compatible con {self.compatibilidad}"
        )


class ItemCarrito:
    """Una línea del carrito: producto + cantidad."""

    def __init__(self, producto: Producto, cantidad: int = 1):
        self.producto = producto
        self.cantidad = cantidad

    @property
    def subtotal(self) -> Dinero:
        return self.producto.precio * self.cantidad  # Dinero.__mul__

    def a_dict(self):
        return {
            "producto_id": self.producto.id,
            "referencia": self.producto.referencia,
            "nombre": self.producto.nombre,
            "ficha": self.producto.ficha(),
            "imagen_url": self.producto.imagen_url,
            "precio": int(self.producto.precio.monto),
            "cantidad": self.cantidad,
            "subtotal": int(self.subtotal.monto),
        }

    def __str__(self):
        return f"{self.cantidad} x {self.producto.nombre} = {self.subtotal}"

    def __repr__(self):
        return f"ItemCarrito(producto={self.producto.id}, cantidad={self.cantidad})"


class Carrito:
    """Carrito de compras que se comporta como un contenedor de Python."""

    def __init__(self, sid: str):
        self.sid = sid
        self._items: dict[int, ItemCarrito] = {}

    # ── operaciones normales ──
    def agregar(self, producto: Producto, cantidad: int = 1):
        actual = self._items[producto.id].cantidad if producto.id in self._items else 0
        if actual + cantidad > producto.stock:
            raise ValueError(f"Stock insuficiente de {producto.nombre} (disponible: {producto.stock})")
        if producto.id in self._items:
            self._items[producto.id].cantidad += cantidad
        else:
            self._items[producto.id] = ItemCarrito(producto, cantidad)
        return self

    def restar(self, producto: Producto):
        item = self._items.get(producto.id)
        if item:
            item.cantidad -= 1
            if item.cantidad <= 0:
                del self._items[producto.id]
        return self

    def quitar(self, producto_id: int):
        self._items.pop(producto_id, None)
        return self

    def vaciar(self):
        self._items.clear()
        return self

    # ── MÉTODOS MÁGICOS ──
    def __len__(self):
        """len(carrito) -> total de unidades."""
        return sum(item.cantidad for item in self._items.values())

    def __iter__(self):
        """for item in carrito -> recorre los ItemCarrito."""
        return iter(self._items.values())

    def __call__(self, descuento: float = 0) -> Dinero:
        """carrito() -> total a pagar; carrito(0.10) aplica 10 % de descuento."""
        subtotal = sum((item.subtotal for item in self), Dinero(0))
        return subtotal * (1 - descuento)

    def __contains__(self, producto):
        """producto in carrito  (acepta un Producto o su id)."""
        pid = producto.id if isinstance(producto, Producto) else producto
        return pid in self._items

    def __getitem__(self, producto_id: int) -> ItemCarrito:
        """carrito[3] -> ItemCarrito del producto 3."""
        return self._items[producto_id]

    def __str__(self):
        return f"Carrito[{self.sid[:8]}]: {len(self)} artículo(s), total {self()}"

    def __repr__(self):
        detalle = [(item.producto.id, item.cantidad) for item in self]
        return f"Carrito(sid={self.sid[:8]!r}, items={detalle})"

    # ── SOBRECARGA DE OPERADORES sobre el carrito ──
    def __iadd__(self, producto: Producto):
        """carrito += producto  -> agrega una unidad."""
        return self.agregar(producto)

    def __isub__(self, producto: Producto):
        """carrito -= producto  -> quita una unidad."""
        return self.restar(producto)
