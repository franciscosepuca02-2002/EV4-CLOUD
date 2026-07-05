"""Checkout: convierte el carrito en una orden y notifica por correo."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app import audit
from app.auth import usuario_actual
from app.clients import enviar_email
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

    detalle_html = ""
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
        detalle_html += f"<li>{it.cantidad} x {it.producto.nombre} — ${it.producto.precio:,.0f}</li>"
        db.delete(it)  # vaciar carrito

    db.commit()
    db.refresh(orden)

    # Correo con el detalle de la compra
    await enviar_email(
        destinatario=usuario.email,
        asunto=f"Detalle de tu compra #{orden.id}",
        cuerpo_html=f"""
            <h2>Gracias por tu compra, {usuario.nombre}</h2>
            <p><b>Número de compra:</b> {orden.id}</p>
            <p><b>Fecha:</b> {datetime.utcnow().strftime('%d-%m-%Y %H:%M')} UTC</p>
            <p><b>Productos:</b></p>
            <ul>{detalle_html}</ul>
            <p><b>Total:</b> ${orden.total:,.0f}</p>
        """,
    )
    await audit.registrar(
        "compra", usuario.email, f"Compra #{orden.id} creada por ${orden.total:,.0f}",
        request.client.host if request.client else "N/A",
    )
    return orden


@router.get("", response_model=list[OrdenOut])
def mis_compras(usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    return db.query(Orden).filter(Orden.usuario_id == usuario.id).order_by(Orden.id.desc()).all()
