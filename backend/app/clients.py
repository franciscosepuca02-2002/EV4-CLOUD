"""Clientes HTTP hacia los microservicios de pagos y notificaciones."""
import logging

import httpx

from app.config import settings

logger = logging.getLogger("clients")


# ---------- Notificaciones (Gmail SMTP + Twilio, en EC2) ----------
async def enviar_email(destinatario: str, asunto: str, cuerpo_html: str):
    try:
        async with httpx.AsyncClient(timeout=15) as c:
            r = await c.post(
                f"{settings.NOTIF_URL}/email",
                json={"destinatario": destinatario, "asunto": asunto, "cuerpo": cuerpo_html},
            )
            return r.json()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Fallo enviando email: %s", exc)
        return {"ok": False, "error": str(exc)}


async def enviar_sms_o_whatsapp(telefono: str, texto: str, canal: str = "sms"):
    endpoint = "whatsapp" if canal == "whatsapp" else "sms"
    try:
        async with httpx.AsyncClient(timeout=15) as c:
            r = await c.post(
                f"{settings.NOTIF_URL}/{endpoint}",
                json={"telefono": telefono, "texto": texto},
            )
            return r.json()
    except Exception as exc:  # noqa: BLE001
        logger.warning("Fallo enviando %s: %s", endpoint, exc)
        return {"ok": False, "error": str(exc)}


# ---------- Pagos (Mercado Pago) ----------
async def procesar_pago_directo(payload: dict):
    async with httpx.AsyncClient(timeout=30) as c:
        r = await c.post(f"{settings.PAGOS_URL}/pagos/directo/procesar", json=payload)
        r.raise_for_status()
        return r.json()
