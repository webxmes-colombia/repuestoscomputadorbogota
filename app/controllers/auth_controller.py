import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from models.user_model import buscar_activo_por_correo, buscar_activo_por_id


router = APIRouter(prefix="/api/auth", tags=["Autenticación"])
bearer = HTTPBearer(auto_error=False)

AUTH_SECRET_KEY = os.getenv(
    "AUTH_SECRET_KEY",
    "desarrollo-local-cambiar-antes-de-publicar",
)
TOKEN_MINUTOS = 30


class LoginRequest(BaseModel):
    correo: str = Field(min_length=5, max_length=120)
    contrasena: str = Field(min_length=1, max_length=256)


def verificar_password_scrypt(contrasena: str, password_hash: str) -> bool:
    """Verifica hashes scrypt con formato generado por Werkzeug."""
    try:
        metodo, sal, digest_hex = password_hash.split("$", 2)
        algoritmo, n, r, p = metodo.split(":", 3)

        if algoritmo != "scrypt":
            return False

        esperado = bytes.fromhex(digest_hex)
        calculado = hashlib.scrypt(
            contrasena.encode("utf-8"),
            salt=sal.encode("utf-8"),
            n=int(n),
            r=int(r),
            p=int(p),
            maxmem=64 * 1024 * 1024,
            dklen=len(esperado),
        )
        return hmac.compare_digest(calculado, esperado)
    except (ValueError, TypeError, UnicodeError):
        return False


@router.post("/login")
def login(datos: LoginRequest):
    usuario = buscar_activo_por_correo(datos.correo.strip().lower())

    if not usuario or not verificar_password_scrypt(
        datos.contrasena,
        usuario["password_hash"],
    ):
        raise HTTPException(
            status_code=401,
            detail="Correo o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )

    ahora = datetime.now(timezone.utc)
    vence = ahora + timedelta(minutes=TOKEN_MINUTOS)

    token = jwt.encode(
        {
            "sub": str(usuario["id"]),
            "rol_id": usuario["rol_id"],
            "rol": usuario["rol"],
            "iat": ahora,
            "exp": vence,
        },
        AUTH_SECRET_KEY,
        algorithm="HS256",
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": TOKEN_MINUTOS * 60,
        "usuario": {
            "id": usuario["id"],
            "nombre": usuario["nombre"],
            "correo": usuario["correo"],
            "rol_id": usuario["rol_id"],
            "rol": usuario["rol"],
        },
    }


def usuario_actual(
    credenciales: HTTPAuthorizationCredentials | None = Depends(bearer),
):
    """Valida el token y vuelve a comprobar que la cuenta siga activa."""
    if not credenciales:
        raise HTTPException(status_code=401, detail="Inicia sesión para continuar")
    try:
        carga = jwt.decode(
            credenciales.credentials,
            AUTH_SECRET_KEY,
            algorithms=["HS256"],
        )
        usuario_id = int(carga["sub"])
    except (jwt.PyJWTError, KeyError, TypeError, ValueError):
        raise HTTPException(status_code=401, detail="La sesión venció. Inicia sesión otra vez")

    usuario = buscar_activo_por_id(usuario_id)
    if not usuario:
        raise HTTPException(status_code=401, detail="La cuenta no está activa")
    return usuario


@router.get("/me")
def perfil_actual(usuario: dict = Depends(usuario_actual)):
    return {"usuario": usuario}
