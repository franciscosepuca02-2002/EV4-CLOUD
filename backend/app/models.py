"""Modelos ORM (usuarios, productos, carrito, órdenes, pagos, archivos)."""
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


class Usuario(Base):
    __tablename__ = "usuarios"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(120), nullable=False)
    email = Column(String(180), unique=True, index=True, nullable=False)
    telefono = Column(String(30), nullable=True)
    hashed_password = Column(String(255), nullable=False)
    es_admin = Column(Boolean, default=False)

    # Validación de cuenta por correo
    activo = Column(Boolean, default=False)
    codigo_validacion = Column(String(6), nullable=True)

    creado_en = Column(DateTime, default=datetime.utcnow)

    ordenes = relationship("Orden", back_populates="usuario")
    archivos = relationship("ArchivoUsuario", back_populates="usuario")


class Producto(Base):
    __tablename__ = "productos"
    id = Column(Integer, primary_key=True, index=True)
    nombre = Column(String(150), nullable=False)
    descripcion = Column(Text, nullable=True)
    precio = Column(Float, nullable=False)
    stock = Column(Integer, default=100)


class ItemCarrito(Base):
    __tablename__ = "items_carrito"
    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False)
    cantidad = Column(Integer, default=1)

    producto = relationship("Producto")


class Orden(Base):
    __tablename__ = "ordenes"
    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    total = Column(Float, nullable=False)
    estado = Column(String(30), default="CREADA")  # CREADA, PAGADA, RECHAZADA
    creado_en = Column(DateTime, default=datetime.utcnow)

    usuario = relationship("Usuario", back_populates="ordenes")
    items = relationship("ItemOrden", back_populates="orden")
    transaccion = relationship("Transaccion", back_populates="orden", uselist=False)


class ItemOrden(Base):
    __tablename__ = "items_orden"
    id = Column(Integer, primary_key=True, index=True)
    orden_id = Column(Integer, ForeignKey("ordenes.id"), nullable=False)
    producto_id = Column(Integer, ForeignKey("productos.id"), nullable=False)
    nombre_producto = Column(String(150))
    precio_unitario = Column(Float)
    cantidad = Column(Integer)

    orden = relationship("Orden", back_populates="items")


class Transaccion(Base):
    __tablename__ = "transacciones"
    id = Column(Integer, primary_key=True, index=True)
    orden_id = Column(Integer, ForeignKey("ordenes.id"), nullable=False)
    id_pago_externo = Column(String(80), nullable=True)  # id de Mercado Pago
    estado = Column(String(30), default="PENDIENTE")
    monto = Column(Float)
    fecha_pago = Column(DateTime, default=datetime.utcnow)

    orden = relationship("Orden", back_populates="transaccion")


class ArchivoUsuario(Base):
    __tablename__ = "archivos_usuario"
    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id"), nullable=False)
    nombre = Column(String(255), nullable=False)
    s3_key = Column(String(500), nullable=False)
    tamano_bytes = Column(Integer, default=0)
    subido_en = Column(DateTime, default=datetime.utcnow)

    usuario = relationship("Usuario", back_populates="archivos")
