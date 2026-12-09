"""Punto de entrada: registra controladores y sirve la capa de vistas."""
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from controllers.auth_controller import router as auth_router
from controllers.dashboard_controller import router as dashboard_router
from controllers.media_controller import router as media_router
from controllers.store_controller import router as store_router

app = FastAPI(title="MetaShop API", description="Tienda con catálogo, carrito y panel de gestión")

app.include_router(auth_router)
app.include_router(dashboard_router)
app.include_router(media_router)
app.include_router(store_router)

# Las rutas API se registran antes del montaje para que no las capture StaticFiles.
VIEWS_DIR = Path(__file__).parent / "views"
app.mount("/", StaticFiles(directory=VIEWS_DIR, html=True), name="views")
