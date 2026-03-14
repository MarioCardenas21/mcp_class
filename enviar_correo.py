import os
import smtplib
from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv()

EMAIL_REMITENTE = os.getenv("EMAIL_REMITENTE")
EMAIL_PASSWORD = os.getenv("EMAIL_PASSWORD")
EMAIL_DESTINO = os.getenv("ALERT_EMAIL")
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))

ARCHIVO_ADJUNTO = "reporte_tareas.xlsx"

if not EMAIL_REMITENTE:
    raise ValueError("Falta EMAIL_REMITENTE en .env")

if not EMAIL_PASSWORD:
    raise ValueError("Falta EMAIL_PASSWORD en .env")

if not EMAIL_DESTINO:
    raise ValueError("Falta ALERT_EMAIL en .env")

if not os.path.exists(ARCHIVO_ADJUNTO):
    raise FileNotFoundError(f"No existe el archivo adjunto: {ARCHIVO_ADJUNTO}")

msg = EmailMessage()
msg["Subject"] = "Reporte automático de tareas en Excel"
msg["From"] = EMAIL_REMITENTE
msg["To"] = EMAIL_DESTINO
msg.set_content(
    "Hola,\n\n"
    "Adjunto encontrarás el reporte automático de tareas en formato Excel.\n\n"
    "Saludos."
)

with open(ARCHIVO_ADJUNTO, "rb") as f:
    msg.add_attachment(
        f.read(),
        maintype="application",
        subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=ARCHIVO_ADJUNTO
    )

with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
    server.starttls()
    server.login(EMAIL_REMITENTE, EMAIL_PASSWORD)
    server.send_message(msg)

print(f"Correo enviado correctamente a {EMAIL_DESTINO}")