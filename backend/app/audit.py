"""
Cliente de auditoría. Emite eventos al microservicio de auditoría de forma
'fire-and-forget': si el servicio de auditoría falla, la operación principal
NUNCA debe romperse.
"""
import logging

import httpx

from app.config import settings

logger = logging.getLogger("audit")


async def registrar(tipo_evento: str, usuario: str, descripcion: str, ip: str | None = None):
    payload = {
        "tipo_evento": tipo_evento,
        "usuario": usuario or "anonimo",
        "descripcion": descripcion,
        "ip": ip,
    }
    try:
        async with httpx.AsyncClient(timeout=3) as client:
            await client.post(f"{settings.AUDITORIA_URL}/eventos", json=payload)
    except Exception as exc:  # noqa: BLE001
        logger.warning("No se pudo registrar evento de auditoría (%s): %s", tipo_evento, exc)
