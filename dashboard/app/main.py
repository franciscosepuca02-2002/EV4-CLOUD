"""
Dashboard de Monitoreo (Evaluación 4) — Opción B: contenedor en ECS Fargate.

Interfaz web que consume el microservicio de auditoría y permite:
  - Consultar eventos registrados
  - Ver fecha/hora y usuario de cada evento
  - Filtrar por tipo y por usuario
  - Ver estadísticas (conteo por tipo)

Variable de entorno:
  AUDITORIA_URL   URL base del microservicio de auditoría (default http://auditoria:8000)
"""
import os

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

AUDITORIA_URL = os.getenv("AUDITORIA_URL", "http://auditoria:8000").rstrip("/")

app = FastAPI(title="Dashboard de Monitoreo", version="1.0.0")
templates = Jinja2Templates(directory="app/templates")


@app.get("/health")
def health():
    return {"status": "ok", "service": "dashboard", "auditoria_url": AUDITORIA_URL}


@app.get("/", response_class=HTMLResponse)
async def home(request: Request, tipo: str = "", usuario: str = ""):
    params = {}
    if tipo:
        params["tipo"] = tipo
    if usuario:
        params["usuario"] = usuario

    eventos, total, tipos, estadisticas, error = [], 0, [], {}, None
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.get(f"{AUDITORIA_URL}/eventos", params=params)
            r.raise_for_status()
            data = r.json()
            eventos, total = data["eventos"], data["total"]

            t = await client.get(f"{AUDITORIA_URL}/tipos")
            tipos = t.json()

            e = await client.get(f"{AUDITORIA_URL}/estadisticas")
            estadisticas = e.json().get("por_tipo", {})
    except Exception as exc:  # noqa: BLE001
        error = f"No se pudo contactar al servicio de auditoría: {exc}"

    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "eventos": eventos,
            "total": total,
            "tipos": tipos,
            "estadisticas": estadisticas,
            "tipo_sel": tipo,
            "usuario_sel": usuario,
            "error": error,
        },
    )
