"""
Gestión de archivos en Amazon S3 (Alternativa B: un bucket, carpeta por usuario).
Controla la cuota de 2 GB por usuario y notifica cada carga por SMS/WhatsApp.
"""
import logging

import boto3
from botocore.exceptions import ClientError
from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from sqlalchemy.orm import Session

from app import audit
from app.auth import usuario_actual
from app.clients import enviar_sms_o_whatsapp
from app.config import settings
from app.database import get_db
from app.models import ArchivoUsuario, Usuario
from app.schemas import ArchivoOut, EspacioOut

logger = logging.getLogger("archivos")
router = APIRouter(prefix="/archivos", tags=["archivos"])

s3 = boto3.client("s3", region_name=settings.AWS_REGION)


def _prefijo(usuario: Usuario) -> str:
    return f"usuarios/{usuario.email}/"


def _espacio_usado(db: Session, usuario: Usuario) -> int:
    total = (
        db.query(ArchivoUsuario)
        .with_entities(ArchivoUsuario.tamano_bytes)
        .filter(ArchivoUsuario.usuario_id == usuario.id)
        .all()
    )
    return sum(t[0] for t in total)


@router.post("", response_model=ArchivoOut, status_code=201)
async def subir(
    request: Request, archivo: UploadFile = File(...),
    usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db),
):
    contenido = await archivo.read()
    tamano = len(contenido)

    usado = _espacio_usado(db, usuario)
    if usado + tamano > settings.CUOTA_BYTES:
        raise HTTPException(status_code=413, detail="Supera la cuota de 2 GB disponible")

    key = f"{_prefijo(usuario)}{archivo.filename}"
    try:
        s3.put_object(Bucket=settings.S3_BUCKET, Key=key, Body=contenido)
    except ClientError as exc:
        logger.exception("Error subiendo a S3")
        raise HTTPException(status_code=500, detail=f"Error S3: {exc}")

    registro = ArchivoUsuario(usuario_id=usuario.id, nombre=archivo.filename, s3_key=key, tamano_bytes=tamano)
    db.add(registro)
    db.commit()
    db.refresh(registro)

    usado_nuevo = usado + tamano
    disponible = settings.CUOTA_BYTES - usado_nuevo

    # Notificación por SMS/WhatsApp (Twilio) — requisito Eval 3
    if usuario.telefono:
        texto = (
            f"Archivo '{archivo.filename}' cargado.\n"
            f"Espacio usado: {usado_nuevo / 1_048_576:.2f} MB\n"
            f"Disponible: {disponible / 1_048_576:.2f} MB"
        )
        await enviar_sms_o_whatsapp(usuario.telefono, texto, canal="whatsapp")

    await audit.registrar(
        "carga_archivo", usuario.email, f"Archivo '{archivo.filename}' ({tamano} bytes) subido",
        request.client.host if request.client else "N/A",
    )
    return ArchivoOut(id=registro.id, nombre=registro.nombre, tamano_bytes=registro.tamano_bytes)


@router.get("", response_model=EspacioOut)
def listar(usuario: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    archivos = db.query(ArchivoUsuario).filter(ArchivoUsuario.usuario_id == usuario.id).all()
    usado = sum(a.tamano_bytes for a in archivos)

    salida = []
    for a in archivos:
        url = None
        try:
            url = s3.generate_presigned_url(
                "get_object", Params={"Bucket": settings.S3_BUCKET, "Key": a.s3_key}, ExpiresIn=3600
            )
        except ClientError:
            pass
        salida.append(ArchivoOut(id=a.id, nombre=a.nombre, tamano_bytes=a.tamano_bytes, url=url))

    return EspacioOut(
        cuota_bytes=settings.CUOTA_BYTES,
        usado_bytes=usado,
        disponible_bytes=settings.CUOTA_BYTES - usado,
        archivos=salida,
    )
