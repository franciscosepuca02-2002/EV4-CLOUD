"""Integración con el microservicio de pagos (Mercado Pago)."""
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app import audit
from app.auth import usuario_actual
from app.clients import enviar_email, procesar_pago_directo
from app.database import get_db
from app.models import ItemOrden, Orden, Transaccion, Usuario
from app.schemas import PagoTarjetaIn

router = APIRouter(prefix="/pagos", tags=["pagos"])


@router.post("/tarjeta")
async def pagar_con_tarjeta(
    datos: PagoTarjetaIn, request: Request,
    usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db),
):
    orden = db.query(Orden).filter(Orden.id == datos.orden_id, Orden.usuario_id == usuario.id).first()
    if not orden:
        raise HTTPException(status_code=404, detail="Orden no encontrada")
    if orden.estado == "PAGADA":
        raise HTTPException(status_code=400, detail="La orden ya fue pagada")

    # Llamar al microservicio de pagos (código del profesor)
    payload = {
        "id_usuario": usuario.id,
        "numero_tarjeta": datos.numero_tarjeta,
        "mes_vencimiento": datos.mes_vencimiento,
        "anio_vencimiento": datos.anio_vencimiento,
        "cvv": datos.cvv,
        "nombre_titular": datos.nombre_titular,
        "email": usuario.email,
        "descripcion": f"Orden #{orden.id}",
        "monto": orden.total,
    }
    try:
        resp = await procesar_pago_directo(payload)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"Error en el servicio de pagos: {exc}")

    data = resp.get("data", {})
    estado = data.get("estado", "PENDIENTE")
    id_pago_externo = str(data.get("mp_payment_id") or data.get("id_pago") or "")

    # Registrar la transacción y actualizar la orden
    trans = Transaccion(
        orden_id=orden.id, id_pago_externo=id_pago_externo,
        estado=estado, monto=orden.total,
    )
    db.add(trans)
    orden.estado = "PAGADA" if estado == "PAGADO" else "RECHAZADA" if estado == "RECHAZADO" else orden.estado
    db.commit()

    # Correo con el DETALLE de la compra + estado del pago (se envía aquí, tras pagar)
    items = db.query(ItemOrden).filter(ItemOrden.orden_id == orden.id).all()
    detalle_html = "".join(
        f"<li>{it.cantidad} x {it.nombre_producto} — ${it.precio_unitario:,.0f}</li>" for it in items
    )
    await enviar_email(
        destinatario=usuario.email,
        asunto=f"Detalle y pago de tu compra #{orden.id}",
        cuerpo_html=f"""
            <h2>Gracias por tu compra, {usuario.nombre}</h2>
            <p><b>Pedido:</b> #{orden.id}</p>
            <p><b>Fecha:</b> {datetime.utcnow().strftime('%d-%m-%Y %H:%M')} UTC</p>
            <p><b>Productos:</b></p>
            <ul>{detalle_html}</ul>
            <p><b>Total:</b> ${orden.total:,.0f}</p>
            <hr>
            <p><b>Estado del pago:</b> {estado}</p>
            <p><b>Identificador de transacción:</b> {id_pago_externo or 'N/A'}</p>
        """,
    )
    await audit.registrar(
        "pago", usuario.email, f"Pago orden #{orden.id} estado {estado} (tx {id_pago_externo})",
        request.client.host if request.client else "N/A",
    )
    return {"ok": True, "estado": estado, "transaccion": id_pago_externo, "orden_id": orden.id}
