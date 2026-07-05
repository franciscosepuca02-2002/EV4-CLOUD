"""Acciones administrativas (crean eventos de auditoría tipo accion_admin)."""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app import audit
from app.auth import admin_actual
from app.database import get_db
from app.models import Producto, Usuario
from app.schemas import ProductoCreate, ProductoOut

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/productos", response_model=ProductoOut, status_code=201)
async def crear_producto(
    datos: ProductoCreate, request: Request,
    admin: Usuario = Depends(admin_actual), db: Session = Depends(get_db),
):
    producto = Producto(**datos.model_dump())
    db.add(producto)
    db.commit()
    db.refresh(producto)
    await audit.registrar(
        "accion_admin", admin.email, f"Creó producto '{producto.nombre}' (id {producto.id})",
        request.client.host if request.client else "N/A",
    )
    return producto


@router.delete("/productos/{producto_id}")
async def eliminar_producto(
    producto_id: int, request: Request,
    admin: Usuario = Depends(admin_actual), db: Session = Depends(get_db),
):
    producto = db.query(Producto).get(producto_id)
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    nombre = producto.nombre
    db.delete(producto)
    db.commit()
    await audit.registrar(
        "accion_admin", admin.email, f"Eliminó producto '{nombre}' (id {producto_id})",
        request.client.host if request.client else "N/A",
    )
    return {"ok": True}
