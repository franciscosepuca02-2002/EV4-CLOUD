"""Esquemas Pydantic (entrada/salida de la API)."""
from typing import List, Optional

from pydantic import BaseModel, EmailStr


# ---------- Usuarios ----------
class UsuarioCreate(BaseModel):
    nombre: str
    email: EmailStr
    telefono: Optional[str] = None
    password: str


class ValidarCuenta(BaseModel):
    email: EmailStr
    codigo: str


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    nombre: str
    es_admin: bool


class UsuarioOut(BaseModel):
    id: int
    nombre: str
    email: EmailStr
    activo: bool
    es_admin: bool

    class Config:
        from_attributes = True


# ---------- Productos ----------
class ProductoCreate(BaseModel):
    nombre: str
    descripcion: Optional[str] = None
    precio: float
    stock: int = 100


class ProductoOut(BaseModel):
    id: int
    nombre: str
    descripcion: Optional[str]
    precio: float
    stock: int

    class Config:
        from_attributes = True


# ---------- Carrito ----------
class ItemCarritoIn(BaseModel):
    producto_id: int
    cantidad: int = 1


class ItemCarritoOut(BaseModel):
    id: int
    producto_id: int
    nombre: str
    precio: float
    cantidad: int
    subtotal: float


# ---------- Compras / Pagos ----------
class OrdenOut(BaseModel):
    id: int
    total: float
    estado: str

    class Config:
        from_attributes = True


class PagoTarjetaIn(BaseModel):
    orden_id: int
    numero_tarjeta: str
    mes_vencimiento: int
    anio_vencimiento: int
    cvv: str
    nombre_titular: str


# ---------- Archivos ----------
class ArchivoOut(BaseModel):
    id: int
    nombre: str
    tamano_bytes: int
    url: Optional[str] = None

    class Config:
        from_attributes = True


class EspacioOut(BaseModel):
    cuota_bytes: int
    usado_bytes: int
    disponible_bytes: int
    archivos: List[ArchivoOut]
