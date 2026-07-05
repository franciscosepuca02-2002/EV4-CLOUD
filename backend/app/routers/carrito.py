"""Carrito de compras del usuario autenticado."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import usuario_actual
from app.database import get_db
from app.models import ItemCarrito, Producto, Usuario
from app.schemas import ItemCarritoIn, ItemCarritoOut

router = APIRouter(prefix="/carrito", tags=["carrito"])


@router.get("", response_model=list[ItemCarritoOut])
def ver_carrito(usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    items = db.query(ItemCarrito).filter(ItemCarrito.usuario_id == usuario.id).all()
    salida = []
    for it in items:
        salida.append(
            ItemCarritoOut(
                id=it.id,
                producto_id=it.producto_id,
                nombre=it.producto.nombre,
                precio=it.producto.precio,
                cantidad=it.cantidad,
                subtotal=round(it.producto.precio * it.cantidad, 2),
            )
        )
    return salida


@router.post("", response_model=ItemCarritoOut, status_code=201)
def agregar(datos: ItemCarritoIn, usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    producto = db.query(Producto).get(datos.producto_id)
    if not producto:
        raise HTTPException(status_code=404, detail="Producto no encontrado")

    item = (
        db.query(ItemCarrito)
        .filter(ItemCarrito.usuario_id == usuario.id, ItemCarrito.producto_id == datos.producto_id)
        .first()
    )
    if item:
        item.cantidad += datos.cantidad
    else:
        item = ItemCarrito(usuario_id=usuario.id, producto_id=datos.producto_id, cantidad=datos.cantidad)
        db.add(item)
    db.commit()
    db.refresh(item)
    return ItemCarritoOut(
        id=item.id,
        producto_id=item.producto_id,
        nombre=producto.nombre,
        precio=producto.precio,
        cantidad=item.cantidad,
        subtotal=round(producto.precio * item.cantidad, 2),
    )


@router.delete("/{item_id}")
def eliminar(item_id: int, usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    item = db.query(ItemCarrito).filter(ItemCarrito.id == item_id, ItemCarrito.usuario_id == usuario.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Ítem no encontrado")
    db.delete(item)
    db.commit()
    return {"ok": True}
