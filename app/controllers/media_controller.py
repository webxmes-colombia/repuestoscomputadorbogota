"""Carga segura de imágenes para el catálogo."""
from pathlib import Path
import re
import unicodedata
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from controllers.auth_controller import usuario_actual

router = APIRouter(prefix="/api/dashboard/images", tags=["Imágenes"])
ROLES_GESTION = {"vendedor", "administrador", "superusuario"}
MAX_BYTES = 5 * 1024 * 1024
UPLOAD_DIR = Path(__file__).resolve().parents[1] / "views" / "uploads" / "products"


def _tipo_imagen(extension: str, contenido: bytes) -> bool:
    if extension in {".jpg", ".jpeg"}:
        return contenido.startswith(b"\xff\xd8\xff")
    if extension == ".png":
        return contenido.startswith(b"\x89PNG\r\n\x1a\n")
    if extension == ".webp":
        return contenido.startswith(b"RIFF") and contenido[8:12] == b"WEBP"
    return False


def _slug_imagen(valor: str, alternativo: str) -> str:
    texto = unicodedata.normalize("NFKD", valor or "").encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", texto.lower()).strip("-")
    return (slug or alternativo)[:48].strip("-") or alternativo


@router.post("/product")
async def subir_imagen_producto(
    file: UploadFile = File(...),
    categoria: str = Form(default=""),
    marca: str = Form(default=""),
    nombre: str = Form(default=""),
    usuario: dict = Depends(usuario_actual),
):
    if usuario["rol"] not in ROLES_GESTION:
        raise HTTPException(403, "Tu cuenta no puede cargar imágenes")

    extension = Path(file.filename or "").suffix.lower()
    contenido = await file.read(MAX_BYTES + 1)
    await file.close()
    if len(contenido) > MAX_BYTES:
        raise HTTPException(413, "La imagen debe pesar máximo 5 MB")
    if not _tipo_imagen(extension, contenido):
        raise HTTPException(415, "Usa una imagen JPG, PNG o WebP válida")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    nombre_archivo = (
        f"{_slug_imagen(categoria, 'productos')}-{_slug_imagen(marca, 'sin-marca')}-"
        f"{_slug_imagen(nombre, 'producto')}-{uuid4().hex[:8]}{extension}"
    )
    (UPLOAD_DIR / nombre_archivo).write_bytes(contenido)
    return {"imagen_url": f"/uploads/products/{nombre_archivo}"}
