from docx import Document
from docx.shared import Pt, Inches, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
import os

doc = Document()

for section in doc.sections:
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)

style = doc.styles["Normal"]
font = style.font
font.name = "Arial"
font.size = Pt(11)

# ==================== PORTADA ====================
for _ in range(6):
    doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run('"Año de la Recuperación y Consolidación de la Economía Peruana"')
run.font.size = Pt(12)
run.italic = True

doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("TRABAJO FINAL")
run.bold = True
run.font.size = Pt(16)

doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run(
    "Sistema inteligente para la gestión y priorización de trámites\n"
    "administrativos en la Municipalidad Provincial de Yau"
)
run.bold = True
run.font.size = Pt(14)
run.font.color.rgb = RGBColor(0, 51, 102)

doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run(
    "Curso: Taller de desarrollo de aplicaciones con machine learning\n"
    "Carrera: Ingeniería de Software con IA - V Semestre"
)
run.font.size = Pt(11)

doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("Docente: [Nombre del docente]")
run.font.size = Pt(11)

doc.add_paragraph()

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
run = p.add_run("Iquitos - Perú\n2026")
run.font.size = Pt(11)

doc.add_page_break()

# ==================== DATOS DEL ESTUDIANTE ====================
doc.add_heading("DATOS DEL ESTUDIANTE", level=1)

table = doc.add_table(rows=5, cols=2)
table.style = "Light Grid Accent 1"
table.alignment = WD_TABLE_ALIGNMENT.CENTER

data = [
    ("Apellidos y Nombres:", "Andrea Zumba Shapiama"),
    ("ID:", "001617276"),
    ("Dirección Zonal/CFP:", "Iquitos"),
    ("Carrera:", "Ingeniería de Software con IA"),
    ("Semestre:", "V"),
]

for i, (label, value) in enumerate(data):
    table.cell(i, 0).text = label
    table.cell(i, 1).text = value

doc.add_paragraph()
p = doc.add_paragraph()
run = p.add_run("Curso/Mód. Formativo: ")
run.bold = True
run.font.size = Pt(11)
run = p.add_run("Taller de desarrollo de aplicaciones con machine learning")
run.font.size = Pt(11)

p = doc.add_paragraph()
run = p.add_run("Tema de Trabajo Final: ")
run.bold = True
run.font.size = Pt(11)
run = p.add_run(
    "Sistema inteligente para la gestión y priorización de trámites "
    "administrativos en la Municipalidad Provincial de Yau"
)
run.font.size = Pt(11)

doc.add_page_break()

# ==================== 1. INFORMACION ====================
doc.add_heading("1. INFORMACION", level=1)
doc.add_heading("Identifica la problematica del caso practico propuesto", level=2)

doc.add_paragraph(
    "La Municipalidad Provincial de Yau enfrenta graves ineficiencias en la gestion de "
    "tramites administrativos debido a su sistema manual, lo que genera largas colas, "
    "errores frecuentes y falta de transparencia para los ciudadanos. La ausencia de "
    "herramientas tecnologicas impide analizar datos para identificar cuellos de botella "
    "o areas criticas, deteriorando la calidad del servicio y la imagen institucional. "
    "Urge modernizar el proceso mediante soluciones innovadoras que agilicen la atencion "
    "y mejoren la experiencia del usuario."
)

doc.add_paragraph(
    "La municipalidad requiere implementar un sistema automatizado basado en machine "
    "learning para optimizar la gestion de tramites, reducir tiempos de espera y minimizar "
    "errores. Ademas, necesita priorizar tramites criticos mediante algoritmos predictivos "
    "y notificar en tiempo real a los ciudadanos sobre el estado de sus solicitudes, "
    "mejorando asi la eficiencia y la satisfaccion ciudadana."
)

doc.add_page_break()

# ==================== PROPUESTA DE SOLUCION Y EVIDENCIAS ====================
doc.add_heading("Trabajo Final", level=1)
doc.add_heading("Identifica propuesta de solucion y evidencias", level=2)

doc.add_paragraph(
    "Se propone un sistema web inteligente desarrollado con Flask (Python) que integra "
    "un modelo de Machine Learning basado en Random Forest para predecir el riesgo de "
    "retraso de los tramites municipales. El sistema permite:"
)

bullets = [
    "Registro y seguimiento de expedientes en tiempo real.",
    "Prediccion automatica de riesgo de retraso (Bajo, Medio, Alto).",
    "Priorizacion inteligente de tramites criticos.",
    "Dashboard con graficos interactivos para la toma de decisiones.",
    "Exportacion de reportes en PDF y Excel.",
    "Alertas simuladas al ciudadano sobre el estado del tramite.",
    "Roles diferenciados: administrador, mesa de partes, trabajador de area.",
]
for b in bullets:
    doc.add_paragraph(b, style="List Bullet")

doc.add_paragraph(
    "Evidencias: Se ha desarrollado un prototipo funcional accesible via web, una base de "
    "datos simulada con registros de prueba, y un modelo RandomForest entrenado con un "
    "dataset generado sinteticamente. El sistema se ejecuta en http://127.0.0.1:5000."
)

output_path = os.path.join(
    "C:\\SEMESTRE V\\proyecto_ml_municipalidad_yau",
    "INFORME_TRABAJO_FINAL.docx"
)
doc.save(output_path)
print(f"Documento guardado en: {output_path}")
print("Secciones: PORTADA, DATOS DEL ESTUDIANTE, 1. INFORMACION, PROPUESTA DE SOLUCION")
