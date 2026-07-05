"""Catálogo de productos."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Producto
from app.schemas import ProductoOut

router = APIRouter(prefix="/productos", tags=["productos"])


@router.get("", response_model=list[ProductoOut])
def listar(db: Session = Depends(get_db)):
    return db.query(Producto).all()


@router.get("/{producto_id}", response_model=ProductoOut)
def detalle(producto_id: int, db: Session = Depends(get_db)):
    p = db.query(Producto).get(producto_id)
    if not p:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return p
