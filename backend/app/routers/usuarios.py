"""Registro, validación de cuenta por correo, login y logout."""
import random

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app import audit
from app.auth import crear_token, hash_password, usuario_actual, verificar_password
from app.clients import enviar_email
from app.database import get_db
from app.models import Usuario
from app.schemas import LoginIn, TokenOut, UsuarioCreate, UsuarioOut, ValidarCuenta

router = APIRouter(prefix="/usuarios", tags=["usuarios"])


def _ip(request: Request) -> str:
    return request.client.host if request.client else "N/A"


@router.post("/registro", response_model=UsuarioOut, status_code=201)
async def registro(datos: UsuarioCreate, request: Request, db: Session = Depends(get_db)):
    if db.query(Usuario).filter(Usuario.email == datos.email).first():
        raise HTTPException(status_code=400, detail="El correo ya está registrado")

    codigo = f"{random.randint(0, 999999):06d}"
    usuario = Usuario(
        nombre=datos.nombre,
        email=datos.email,
        telefono=datos.telefono,
        hashed_password=hash_password(datos.password),
        activo=False,
        codigo_validacion=codigo,
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)

    # Enviar código por correo (Gmail SMTP a través del micro de notificaciones)
    await enviar_email(
        destinatario=datos.email,
        asunto="Código de validación de tu cuenta",
        cuerpo_html=f"""
            <h2>¡Bienvenido/a {datos.nombre}!</h2>
            <p>Tu código de validación es:</p>
            <h1 style="letter-spacing:4px">{codigo}</h1>
            <p>Ingrésalo en la plataforma para activar tu cuenta.</p>
        """,
    )
    await audit.registrar("registro_usuario", datos.email, "Nuevo registro de usuario", _ip(request))
    return usuario


@router.post("/validar")
async def validar(datos: ValidarCuenta, request: Request, db: Session = Depends(get_db)):
    usuario = db.query(Usuario).filter(Usuario.email == datos.email).first()
    if not usuario:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    if usuario.activo:
        return {"ok": True, "mensaje": "La cuenta ya estaba activada"}
    if usuario.codigo_validacion != datos.codigo:
        raise HTTPException(status_code=400, detail="Código de validación incorrecto")

    usuario.activo = True
    usuario.codigo_validacion = None
    db.commit()
    await audit.registrar("validacion_cuenta", datos.email, "Cuenta validada por código", _ip(request))
    return {"ok": True, "mensaje": "Cuenta activada correctamente"}


@router.post("/login", response_model=TokenOut)
async def login(cred: LoginIn, request: Request, db: Session = Depends(get_db)):
    usuario = db.query(Usuario).filter(Usuario.email == cred.email).first()
    if not usuario or not verificar_password(cred.password, usuario.hashed_password):
        raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos")
    if not usuario.activo:
        raise HTTPException(status_code=403, detail="Debes validar tu cuenta antes de iniciar sesión")

    token = crear_token({"sub": usuario.email})
    await audit.registrar("inicio_sesion", usuario.email, "Inicio de sesión", _ip(request))
    return TokenOut(access_token=token, nombre=usuario.nombre, es_admin=usuario.es_admin)


@router.post("/logout")
async def logout(request: Request, usuario: Usuario = Depends(usuario_actual)):
    # JWT es stateless: el logout se registra para auditoría; el front borra el token.
    await audit.registrar("cierre_sesion", usuario.email, "Cierre de sesión", _ip(request))
    return {"ok": True, "mensaje": "Sesión cerrada"}


@router.get("/me", response_model=UsuarioOut)
def me(usuario: Usuario = Depends(usuario_actual)):
    return usuario
