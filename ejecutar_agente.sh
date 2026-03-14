#!/bin/bash

export HOME="/home/mario"
export NVM_BIN="$HOME/.nvm/versions/node/v24.13.1/bin"
export PATH="$NVM_BIN:/usr/bin:/bin:/usr/local/bin"

PROYECTO="$HOME/Documentos/Proyectos/ia/mcp"
LOG_FILE="$PROYECTO/log_agente.txt"

cd "$PROYECTO"

echo "===== INICIO $(date '+%Y-%m-%d %H:%M:%S') =====" >> "$LOG_FILE"

if [ -f "$PROYECTO/.env" ]; then
  set -a
  source "$PROYECTO/.env"
  set +a
fi

source "$PROYECTO/.venv/bin/activate"

echo "[1/4] Generando Excel..." >> "$LOG_FILE"
python3 generar_excel.py >> "$LOG_FILE" 2>&1

echo "[2/4] Creando eventos en Calendar..." >> "$LOG_FILE"
python3 crear_eventos_calendar.py >> "$LOG_FILE" 2>&1

echo "[3/4] Enviando correo con adjunto..." >> "$LOG_FILE"
python3 enviar_correo.py >> "$LOG_FILE" 2>&1

echo "[4/4] Generando resumen con Gemini (opcional)..." >> "$LOG_FILE"
/home/mario/.nvm/versions/node/v24.13.1/bin/gemini \
-p "Lee data/tareas.csv y genera un resumen corto en español de la ejecución del agente: tareas leídas, pendientes, vencidas y observaciones. No intentes crear eventos ni enviar correos. Solo resume." \
--yolo >> "$LOG_FILE" 2>&1 || echo "Gemini no disponible o sin capacidad. Se omitió el resumen." >> "$LOG_FILE"

echo "===== FIN $(date '+%Y-%m-%d %H:%M:%S') =====" >> "$LOG_FILE"