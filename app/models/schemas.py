"""Esquemas de entrada y validación usados por los controladores."""
from typing import Literal

from pydantic import BaseModel, Field


class ProductoRef(BaseModel):
    producto_id: int


class Checkout(BaseModel):
    cliente: str = Field(min_length=3, max_length=100)
    email: str = Field(min_length=5, max_length=120)
    metodo_pago: Literal["nequi", "daviplata"] = "nequi"
    tipo_documento: Literal["CC", "NIT", "CE", "PASAPORTE"]
    numero_documento: str = Field(min_length=4, max_length=30)
    telefono: str = Field(min_length=7, max_length=30)
    direccion: str = Field(min_length=5, max_length=180)
    ciudad: str = Field(min_length=2, max_length=80)
    departamento: str = Field(min_length=2, max_length=80)


class ProductoGestion(BaseModel):
    referencia: str = Field(min_length=2, max_length=40)
    nombre: str = Field(min_length=2, max_length=100)
    categoria: str = Field(min_length=2, max_length=50)
    descripcion: str = Field(default="", max_length=255)
    comentarios: str = Field(default="", max_length=500)
    precio: int = Field(gt=0, le=999999999)
    stock: int = Field(ge=0, le=999999)
    imagen_url: str = Field(min_length=1, max_length=255)
    tipo_producto: Literal["producto", "portatil", "teclado"] = "producto"
    marca: str | None = Field(default=None, max_length=60)
    pantalla_pulgadas: float | None = Field(default=None, gt=0, le=100)
    ram_gb: int | None = Field(default=None, gt=0, le=4096)
    tipo_instalacion: Literal["grapado", "sobreponer"] | None = None
    retroiluminacion: bool | None = None
    compatibilidad: str | None = Field(default=None, max_length=255)
