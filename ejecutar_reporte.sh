#!/bin/bash
set -e

PROYECTO="$HOME/Documentos/Proyectos/ia/mcp"
LOG_FILE="$PROYECTO/reporte_automatico.log"

echo "===============================" >> "$LOG_FILE"
echo "Inicio: $(date '+%Y-%m-%d %H:%M:%S')" >> "$LOG_FILE"

cd "$PROYECTO"
source .venv/bin/activate

echo "Generando Excel..." >> "$LOG_FILE"
python3 generar_excel.py >> "$LOG_FILE" 2>&1

echo "Enviando correo..." >> "$LOG_FILE"
python3 enviar_correo.py >> "$LOG_FILE" 2>&1

echo "Proceso completado: $(date '+%Y-%m-%d %H:%M:%S')" >> "$LOG_FILE"
echo "===============================" >> "$LOG_FILE"