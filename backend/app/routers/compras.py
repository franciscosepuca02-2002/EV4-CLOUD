"""Checkout: convierte el carrito en una orden. El correo de detalle se envía
al confirmarse el pago (ver pagos.py), no aquí."""
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app import audit
from app.auth import usuario_actual
from app.database import get_db
from app.models import ItemCarrito, ItemOrden, Orden, Usuario
from app.schemas import OrdenOut

router = APIRouter(prefix="/compras", tags=["compras"])


@router.post("/checkout", response_model=OrdenOut, status_code=201)
async def checkout(request: Request, usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    items = db.query(ItemCarrito).filter(ItemCarrito.usuario_id == usuario.id).all()
    if not items:
        raise HTTPException(status_code=400, detail="El carrito está vacío")

    total = round(sum(it.producto.precio * it.cantidad for it in items), 2)
    orden = Orden(usuario_id=usuario.id, total=total, estado="CREADA")
    db.add(orden)
    db.flush()  # obtener orden.id

    for it in items:
        db.add(
            ItemOrden(
                orden_id=orden.id,
                producto_id=it.producto_id,
                nombre_producto=it.producto.nombre,
                precio_unitario=it.producto.precio,
                cantidad=it.cantidad,
            )
        )
        db.delete(it)  # vaciar carrito

    db.commit()
    db.refresh(orden)

    # NO se envía correo aquí: el detalle de la compra se manda al confirmarse
    # el pago (pagos.py). Aquí solo se registra el evento de auditoría.
    await audit.registrar(
        "compra", usuario.email, f"Compra #{orden.id} creada por ${orden.total:,.0f}",
        request.client.host if request.client else "N/A",
    )
    return orden


@router.get("", response_model=list[OrdenOut])
def mis_compras(usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    return db.query(Orden).filter(Orden.usuario_id == usuario.id).order_by(Orden.id.desc()).all()
