import os
from datetime import datetime
import pandas as pd
from dotenv import load_dotenv

load_dotenv()

CSV_PATH = os.getenv("TASKS_CSV_PATH", "data/tareas.csv")
OUTPUT_FILE = "reporte_tareas.xlsx"

if not os.path.exists(CSV_PATH):
    raise FileNotFoundError(f"No existe el archivo CSV: {CSV_PATH}")

df = pd.read_csv(CSV_PATH)

columnas_requeridas = {"Tarea", "Curso", "Fecha_Entrega", "Estado"}
faltantes = columnas_requeridas - set(df.columns)
if faltantes:
    raise ValueError(f"Faltan columnas en el CSV: {', '.join(faltantes)}")

df["Fecha_Entrega_dt"] = pd.to_datetime(df["Fecha_Entrega"], errors="coerce")
ahora = pd.Timestamp.now()

df["Vencida"] = (
    (df["Fecha_Entrega_dt"] < ahora) &
    (df["Estado"].astype(str).str.strip().str.lower() != "entregado")
)

resumen_general = pd.DataFrame({
    "Indicador": [
        "Total de tareas",
        "Pendientes",
        "Entregadas",
        "Vencidas no entregadas",
        "Fecha de generación"
    ],
    "Valor": [
        len(df),
        int((df["Estado"].astype(str).str.strip().str.lower() == "pendiente").sum()),
        int((df["Estado"].astype(str).str.strip().str.lower() == "entregado").sum()),
        int(df["Vencida"].sum()),
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ]
})

resumen_estado = df["Estado"].fillna("Sin estado").value_counts().reset_index()
resumen_estado.columns = ["Estado", "Cantidad"]

resumen_curso = df["Curso"].fillna("Sin curso").value_counts().reset_index()
resumen_curso.columns = ["Curso", "Cantidad"]

with pd.ExcelWriter(OUTPUT_FILE, engine="xlsxwriter") as writer:
    df_export = df.drop(columns=["Fecha_Entrega_dt"])
    df_export.to_excel(writer, sheet_name="Datos", index=False)
    resumen_general.to_excel(writer, sheet_name="Resumen", index=False, startrow=0)
    resumen_estado.to_excel(writer, sheet_name="Resumen", index=False, startrow=8)
    resumen_curso.to_excel(writer, sheet_name="Resumen", index=False, startrow=8, startcol=4)

    workbook = writer.book
    ws_datos = writer.sheets["Datos"]
    ws_resumen = writer.sheets["Resumen"]

    header_fmt = workbook.add_format({
        "bold": True,
        "border": 1,
        "align": "center",
        "valign": "vcenter"
    })

    cell_fmt = workbook.add_format({"border": 1})

    for col_num, value in enumerate(df_export.columns):
        ws_datos.write(0, col_num, value, header_fmt)

    for i, col in enumerate(df_export.columns):
        max_len = max(len(str(col)), df_export[col].astype(str).map(len).max() if len(df_export) else 10)
        ws_datos.set_column(i, i, min(max_len + 2, 30), cell_fmt)

    ws_resumen.set_column("A:B", 28)
    ws_resumen.set_column("E:F", 22)

    for col_num, value in enumerate(resumen_general.columns):
        ws_resumen.write(0, col_num, value, header_fmt)

    for col_num, value in enumerate(resumen_estado.columns):
        ws_resumen.write(8, col_num, value, header_fmt)

    for col_num, value in enumerate(resumen_curso.columns):
        ws_resumen.write(8, 4 + col_num, value, header_fmt)

    chart_estado = workbook.add_chart({"type": "column"})
    chart_estado.add_series({
        "name": "Tareas por estado",
        "categories": ["Resumen", 9, 0, 8 + len(resumen_estado), 0],
        "values": ["Resumen", 9, 1, 8 + len(resumen_estado), 1],
    })
    chart_estado.set_title({"name": "Tareas por Estado"})
    chart_estado.set_x_axis({"name": "Estado"})
    chart_estado.set_y_axis({"name": "Cantidad"})
    ws_resumen.insert_chart("H2", chart_estado)

    chart_curso = workbook.add_chart({"type": "pie"})
    chart_curso.add_series({
        "name": "Tareas por curso",
        "categories": ["Resumen", 9, 4, 8 + len(resumen_curso), 4],
        "values": ["Resumen", 9, 5, 8 + len(resumen_curso), 5],
        "data_labels": {"percentage": True}
    })
    chart_curso.set_title({"name": "Distribución por Curso"})
    ws_resumen.insert_chart("H18", chart_curso)

print(f"Excel generado correctamente: {OUTPUT_FILE}")