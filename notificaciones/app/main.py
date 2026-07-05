"""
Microservicio de Notificaciones (Evaluación 3/4) — se despliega en EC2 (Docker).

Envía:
  - Correos por Gmail SMTP (indicación del profesor: NO Amazon SES).
  - SMS y WhatsApp por Twilio.

Variables de entorno (ver .env.example):
  GMAIL_USER, GMAIL_APP_PASSWORD
  TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE_NUMBER, TWILIO_WHATSAPP_NUMBER
"""
import logging
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, EmailStr

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s - %(message)s")
logger = logging.getLogger(__name__)

# --- Gmail SMTP ---
GMAIL_USER = os.getenv("GMAIL_USER", "")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD", "")
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))

# --- Twilio ---
TWILIO_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_FROM_SMS = os.getenv("TWILIO_PHONE_NUMBER", "")
TWILIO_FROM_WA = os.getenv("TWILIO_WHATSAPP_NUMBER", "")  # ej. +14155238886 (sandbox)

app = FastAPI(title="Microservicio de Notificaciones", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class Correo(BaseModel):
    destinatario: EmailStr
    asunto: str
    cuerpo: str  # admite HTML


class Mensaje(BaseModel):
    telefono: str  # formato E.164, ej. +56912345678
    texto: str


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "notificaciones",
        "gmail": "configurado" if GMAIL_USER and GMAIL_APP_PASSWORD else "faltan credenciales",
        "twilio": "configurado" if TWILIO_SID and TWILIO_TOKEN else "faltan credenciales",
    }


@app.post("/email")
def enviar_email(c: Correo):
    if not (GMAIL_USER and GMAIL_APP_PASSWORD):
        raise HTTPException(status_code=500, detail="Gmail SMTP no configurado")

    msg = MIMEMultipart("alternative")
    msg["From"] = GMAIL_USER
    msg["To"] = c.destinatario
    msg["Subject"] = c.asunto
    msg.attach(MIMEText(c.cuerpo, "html", "utf-8"))

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=20) as server:
            server.starttls()
            server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
            server.send_message(msg)
        logger.info("Correo enviado a %s", c.destinatario)
        return {"ok": True, "canal": "email", "destinatario": c.destinatario}
    except Exception as exc:  # noqa: BLE001
        logger.exception("Error enviando correo")
        raise HTTPException(status_code=500, detail=f"Error SMTP: {exc}")


def _twilio_client():
    if not (TWILIO_SID and TWILIO_TOKEN):
        raise HTTPException(status_code=500, detail="Twilio no configurado")
    from twilio.rest import Client  # import perezoso
    return Client(TWILIO_SID, TWILIO_TOKEN)


@app.post("/sms")
def enviar_sms(m: Mensaje):
    client = _twilio_client()
    try:
        msg = client.messages.create(body=m.texto, from_=TWILIO_FROM_SMS, to=m.telefono)
        logger.info("SMS enviado a %s (sid=%s)", m.telefono, msg.sid)
        return {"ok": True, "canal": "sms", "sid": msg.sid}
    except Exception as exc:  # noqa: BLE001
        logger.exception("Error enviando SMS")
        raise HTTPException(status_code=500, detail=f"Error Twilio SMS: {exc}")


@app.post("/whatsapp")
def enviar_whatsapp(m: Mensaje):
    client = _twilio_client()
    try:
        msg = client.messages.create(
            body=m.texto,
            from_=f"whatsapp:{TWILIO_FROM_WA}",
            to=f"whatsapp:{m.telefono}",
        )
        logger.info("WhatsApp enviado a %s (sid=%s)", m.telefono, msg.sid)
        return {"ok": True, "canal": "whatsapp", "sid": msg.sid}
    except Exception as exc:  # noqa: BLE001
        logger.exception("Error enviando WhatsApp")
        raise HTTPException(status_code=500, detail=f"Error Twilio WhatsApp: {exc}")
