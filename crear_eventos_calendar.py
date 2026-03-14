import os
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
from dotenv import load_dotenv

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

TZ = ZoneInfo("America/Guatemala")
load_dotenv()

SCOPES = ["https://www.googleapis.com/auth/calendar"]

BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / os.getenv("TASKS_CSV_PATH", "data/tareas.csv")
CREDENTIALS_PATH = BASE_DIR / "credentials.json"
TOKEN_PATH = BASE_DIR / "token.json"
CALENDAR_ID = os.getenv("CALENDAR_ID", "primary")


def obtener_servicio_calendar():
    creds = None

    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    elif not creds or not creds.valid:
        if not CREDENTIALS_PATH.exists():
            raise FileNotFoundError(
                f"No se encontró {CREDENTIALS_PATH}. "
                "Debes colocar ahí tu archivo credentials.json de Google Cloud."
            )

        flow = InstalledAppFlow.from_client_secrets_file(str(CREDENTIALS_PATH), SCOPES)
        creds = flow.run_local_server(port=0)

        with open(TOKEN_PATH, "w", encoding="utf-8") as token_file:
            token_file.write(creds.to_json())

    service = build("calendar", "v3", credentials=creds)
    return service


def cargar_csv(csv_path: Path) -> pd.DataFrame:
    if not csv_path.exists():
        raise FileNotFoundError(f"No existe el archivo CSV: {csv_path}")

    df = pd.read_csv(csv_path)

    columnas_requeridas = {"Tarea", "Curso", "Fecha_Entrega", "Estado"}
    faltantes = columnas_requeridas - set(df.columns)
    if faltantes:
        raise ValueError(f"Faltan columnas en el CSV: {', '.join(sorted(faltantes))}")

    return df


def normalizar_tareas(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["Estado_norm"] = df["Estado"].astype(str).str.strip().str.lower()
    df["Fecha_Entrega_dt"] = pd.to_datetime(df["Fecha_Entrega"], errors="coerce")
    return df


def asegurar_timezone(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=TZ)
    return dt


def buscar_evento_duplicado(service, calendar_id: str, titulo: str, inicio: datetime) -> bool:
    inicio = asegurar_timezone(inicio)

    time_min = (inicio - timedelta(minutes=1)).isoformat()
    time_max = (inicio + timedelta(minutes=1)).isoformat()

    eventos = (
        service.events()
        .list(
            calendarId=calendar_id,
            timeMin=time_min,
            timeMax=time_max,
            singleEvents=True,
            orderBy="startTime",
            q=titulo,
        )
        .execute()
    )

    for evento in eventos.get("items", []):
        event_title = evento.get("summary", "").strip()
        event_start = evento.get("start", {}).get("dateTime") or evento.get("start", {}).get("date")

        if event_title == titulo and event_start:
            try:
                start_dt = datetime.fromisoformat(event_start.replace("Z", "+00:00"))
                if abs((start_dt - inicio).total_seconds()) < 60:
                    return True
            except Exception:
                return True

    return False


def crear_evento(service, calendar_id: str, tarea: str, curso: str, inicio: datetime, estado: str):
    inicio = asegurar_timezone(inicio)
    fin = inicio + timedelta(hours=1)
    titulo = f"Entrega: {tarea} - {curso}"

    descripcion = (
        f"Tarea: {tarea}\n"
        f"Curso: {curso}\n"
        f"Estado: {estado}\n"
        f"Origen: data/tareas.csv"
    )

    evento = {
        "summary": titulo,
        "description": descripcion,
        "start": {
            "dateTime": inicio.isoformat(),
            "timeZone": "America/Guatemala",
        },
        "end": {
            "dateTime": fin.isoformat(),
            "timeZone": "America/Guatemala",
        },
        "reminders": {
            "useDefault": False,
            "overrides": [
                {"method": "popup", "minutes": 60},
            ],
        },
    }

    creado = service.events().insert(calendarId=calendar_id, body=evento).execute()
    return creado


def main():
    print("Iniciando creación de eventos en Google Calendar...")

    service = obtener_servicio_calendar()
    df = cargar_csv(CSV_PATH)
    df = normalizar_tareas(df)

    total_leidas = len(df)
    pendientes = df[df["Estado_norm"] == "pendiente"]

    eventos_creados = 0
    duplicados = 0
    errores = 0

    if pendientes.empty:
        print("No hay tareas pendientes para calendarizar.")
        print(f"Total de tareas leídas: {total_leidas}")
        return

    for _, fila in pendientes.iterrows():
        tarea = str(fila["Tarea"]).strip()
        curso = str(fila["Curso"]).strip()
        estado = str(fila["Estado"]).strip()
        fecha_entrega = fila["Fecha_Entrega_dt"]

        if pd.isna(fecha_entrega):
            print(f"[ERROR] Fecha inválida para la tarea: {tarea}")
            errores += 1
            continue

        titulo = f"Entrega: {tarea} - {curso}"
        inicio_dt = asegurar_timezone(fecha_entrega.to_pydatetime())

        try:
            if buscar_evento_duplicado(service, CALENDAR_ID, titulo, inicio_dt):
                print(f"[DUPLICADO] Ya existe: {titulo}")
                duplicados += 1
                continue

            creado = crear_evento(
                service=service,
                calendar_id=CALENDAR_ID,
                tarea=tarea,
                curso=curso,
                inicio=inicio_dt,
                estado=estado,
            )

            print(f"[CREADO] {titulo}")
            print(f"         Link: {creado.get('htmlLink', 'sin enlace')}")
            eventos_creados += 1

        except Exception as e:
            print(f"[ERROR] No se pudo crear el evento para '{titulo}': {e}")
            errores += 1

    print("\nResumen de calendarización")
    print(f"Total de tareas leídas: {total_leidas}")
    print(f"Tareas pendientes evaluadas: {len(pendientes)}")
    print(f"Eventos creados: {eventos_creados}")
    print(f"Duplicados evitados: {duplicados}")
    print(f"Errores detectados: {errores}")


if __name__ == "__main__":
    main()