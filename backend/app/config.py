"""Configuración central del backend (leída desde variables de entorno)."""
import os


class Settings:
    # Base de datos: en AWS usa el endpoint de RDS; en local por defecto SQLite.
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./ventas.db")

    # Seguridad / JWT
    SECRET_KEY: str = os.getenv("SECRET_KEY", "cambia-esta-clave-en-produccion")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "120"))

    # URLs de los otros microservicios (Service Connect / DNS interno en ECS)
    AUDITORIA_URL: str = os.getenv("AUDITORIA_URL", "http://auditoria:8000").rstrip("/")
    PAGOS_URL: str = os.getenv("PAGOS_URL", "http://pagos:8002").rstrip("/")
    NOTIF_URL: str = os.getenv("NOTIF_URL", "http://notificaciones:8000").rstrip("/")

    # S3 (Alternativa B: un bucket con carpeta por usuario)
    S3_BUCKET: str = os.getenv("S3_BUCKET_NAME", "ev3-cloud-storage-franciscosepuca")
    AWS_REGION: str = os.getenv("AWS_REGION", "us-east-2")
    CUOTA_BYTES: int = int(os.getenv("CUOTA_BYTES", str(2 * 1024 * 1024 * 1024)))  # 2 GB

    # Mercado Pago (para tokenización de tarjeta en el front, referencia)
    MP_PUBLIC_KEY: str = os.getenv("MP_PUBLIC_KEY", "")


settings = Settings()
