"""
Backend principal (API REST) del Sistema de Ventas Online — Evaluación 4.

Orquesta: usuarios, productos, carrito, compras, pagos (Mercado Pago) y archivos (S3).
Emite eventos al microservicio de Auditoría en cada acción relevante y dispara
notificaciones (correo Gmail SMTP / SMS / WhatsApp) vía el microservicio en EC2.
"""
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import audit
from app.auth import hash_password
from app.database import Base, SessionLocal, engine
from app.models import Producto, Usuario
from app.routers import admin, archivos, carrito, compras, pagos, productos, usuarios

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s - %(message)s")
logger = logging.getLogger("backend")

app = FastAPI(
    title="Backend Ventas Online",
    description="API principal del sistema de ventas (Evaluación 4 - Cloud Computing UCM)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # en producción, restringir a https://ucmtesting.online
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def seed():
    """Crea tablas y datos iniciales (productos + usuario admin) si no existen."""
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(Producto).count() == 0:
            db.add_all([
                Producto(nombre="Notebook Pro 14", descripcion="Portátil 16GB RAM", precio=899990, stock=10),
                Producto(nombre="Mouse Inalámbrico", descripcion="Ergonómico", precio=15990, stock=50),
                Producto(nombre="Teclado Mecánico", descripcion="Switches azules", precio=45990, stock=30),
                Producto(nombre="Monitor 27\"", descripcion="QHD 165Hz", precio=239990, stock=15),
            ])
        if not db.query(Usuario).filter(Usuario.email == "admin@ucmtesting.online").first():
            db.add(Usuario(
                nombre="Administrador",
                email="admin@ucmtesting.online",
                hashed_password=hash_password("Admin1234"),
                es_admin=True,
                activo=True,
            ))
        db.commit()
    finally:
        db.close()


@app.on_event("startup")
def on_startup():
    seed()


@app.get("/health")
def health():
    return {"status": "ok", "service": "backend"}


@app.exception_handler(Exception)
async def manejador_errores(request: Request, exc: Exception):
    """Registra errores relevantes del sistema en auditoría."""
    logger.exception("Error no controlado")
    await audit.registrar(
        "error", "sistema", f"{type(exc).__name__}: {exc}",
        request.client.host if request.client else "N/A",
    )
    return JSONResponse(status_code=500, content={"detail": "Error interno del servidor"})


# Routers
app.include_router(usuarios.router)
app.include_router(productos.router)
app.include_router(carrito.router)
app.include_router(compras.router)
app.include_router(pagos.router)
app.include_router(archivos.router)
app.include_router(admin.router)
