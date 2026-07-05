"""
Microservicio de Auditoría y Monitoreo (Evaluación 4).

Registra todos los eventos relevantes de la plataforma en Amazon DynamoDB y
permite consultarlos (con filtros por tipo o usuario) para el dashboard.

Variables de entorno:
  AWS_REGION       Región de DynamoDB (default us-east-2)
  DDB_TABLE        Nombre de la tabla (default AuditoriaEventos)
  DDB_ENDPOINT     (opcional) endpoint local para DynamoDB Local en pruebas
"""
import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Optional

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s - %(message)s")
logger = logging.getLogger(__name__)

TABLE = os.getenv("DDB_TABLE", "AuditoriaEventos")
REGION = os.getenv("AWS_REGION", "us-east-2")
ENDPOINT = os.getenv("DDB_ENDPOINT")  # ej. http://dynamodb-local:8000 para pruebas

_resource_kwargs = {"region_name": REGION}
if ENDPOINT:
    _resource_kwargs["endpoint_url"] = ENDPOINT

dynamodb = boto3.resource("dynamodb", **_resource_kwargs)
tabla = dynamodb.Table(TABLE)

# Eventos mínimos exigidos por la pauta (Evaluación 4)
TIPOS_VALIDOS = {
    "registro_usuario",
    "inicio_sesion",
    "cierre_sesion",
    "compra",
    "pago",
    "carga_archivo",
    "validacion_cuenta",
    "error",
    "accion_admin",
}

app = FastAPI(
    title="Microservicio de Auditoría",
    description="Registro y consulta de eventos del sistema (DynamoDB)",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class EventoIn(BaseModel):
    tipo_evento: str
    usuario: Optional[str] = "anonimo"
    descripcion: str
    ip: Optional[str] = None


@app.get("/health")
def health():
    return {"status": "ok", "service": "auditoria", "tabla": TABLE, "region": REGION}


@app.get("/tipos")
def tipos():
    """Lista de tipos de evento válidos (para poblar el filtro del dashboard)."""
    return sorted(TIPOS_VALIDOS)


@app.post("/eventos", status_code=201)
def registrar_evento(e: EventoIn):
    """Registra un evento de auditoría en DynamoDB."""
    if e.tipo_evento not in TIPOS_VALIDOS:
        logger.warning("Tipo de evento no estándar recibido: %s", e.tipo_evento)

    item = {
        "id": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "tipo_evento": e.tipo_evento,
        "usuario": e.usuario or "anonimo",
        "descripcion": e.descripcion,
        "ip": e.ip or "N/A",
    }
    try:
        tabla.put_item(Item=item)
    except ClientError as exc:
        logger.exception("Error guardando evento en DynamoDB")
        raise HTTPException(status_code=500, detail=f"Error DynamoDB: {exc}")
    return {"ok": True, "evento": item}


@app.get("/eventos")
def listar_eventos(
    tipo: Optional[str] = None,
    usuario: Optional[str] = None,
    limit: int = Query(100, le=500),
):
    """
    Devuelve eventos ordenados del más reciente al más antiguo.
    - filtra por `tipo` usando el GSI tipo-fecha-index
    - filtra por `usuario` usando el GSI usuario-fecha-index
    - sin filtros hace un scan (limitado)
    """
    try:
        if tipo:
            resp = tabla.query(
                IndexName="tipo-fecha-index",
                KeyConditionExpression=Key("tipo_evento").eq(tipo),
                ScanIndexForward=False,
                Limit=limit,
            )
        elif usuario:
            resp = tabla.query(
                IndexName="usuario-fecha-index",
                KeyConditionExpression=Key("usuario").eq(usuario),
                ScanIndexForward=False,
                Limit=limit,
            )
        else:
            resp = tabla.scan(Limit=limit)
    except ClientError as exc:
        logger.exception("Error consultando DynamoDB")
        raise HTTPException(status_code=500, detail=f"Error DynamoDB: {exc}")

    items = sorted(resp.get("Items", []), key=lambda x: x.get("timestamp", ""), reverse=True)
    return {"total": len(items), "eventos": items}


@app.get("/estadisticas")
def estadisticas():
    """Conteo de eventos por tipo (para tarjetas/estadísticas del dashboard)."""
    try:
        resp = tabla.scan(ProjectionExpression="tipo_evento")
    except ClientError as exc:
        raise HTTPException(status_code=500, detail=f"Error DynamoDB: {exc}")
    conteo: dict[str, int] = {}
    for it in resp.get("Items", []):
        t = it.get("tipo_evento", "desconocido")
        conteo[t] = conteo.get(t, 0) + 1
    return {"total": sum(conteo.values()), "por_tipo": conteo}
