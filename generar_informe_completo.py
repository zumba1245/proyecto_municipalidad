from docx import Document
from docx.shared import Pt, Cm, RGBColor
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
for i, (label, value) in enumerate([
    ("Apellidos y Nombres:", "Andrea Zumba Shapiama"),
    ("ID:", "001617276"),
    ("Dirección Zonal/CFP:", "Iquitos"),
    ("Carrera:", "Ingeniería de Software con IA"),
    ("Semestre:", "V"),
]):
    table.cell(i, 0).text = label
    table.cell(i, 1).text = value

doc.add_paragraph()
p = doc.add_paragraph()
run = p.add_run("Curso/Mód. Formativo: "); run.bold = True; run.font.size = Pt(11)
run = p.add_run("Taller de desarrollo de aplicaciones con machine learning"); run.font.size = Pt(11)
p = doc.add_paragraph()
run = p.add_run("Tema de Trabajo Final: "); run.bold = True; run.font.size = Pt(11)
run = p.add_run("Sistema inteligente para la gestión y priorización de trámites administrativos en la Municipalidad Provincial de Yau"); run.font.size = Pt(11)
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
for b in [
    "Registro y seguimiento de expedientes en tiempo real.",
    "Prediccion automatica de riesgo de retraso (Bajo, Medio, Alto).",
    "Priorizacion inteligente de tramites criticos.",
    "Dashboard con graficos interactivos para la toma de decisiones.",
    "Exportacion de reportes en PDF y Excel.",
    "Alertas simuladas al ciudadano sobre el estado del tramite.",
    "Roles diferenciados: administrador, mesa de partes, trabajador de area.",
]:
    doc.add_paragraph(b, style="List Bullet")

doc.add_paragraph(
    "Evidencias: Se ha desarrollado un prototipo funcional accesible via web, una base de "
    "datos simulada con registros de prueba, y un modelo RandomForest entrenado con un "
    "dataset generado sinteticamente. El sistema se ejecuta en http://127.0.0.1:5000."
)
doc.add_page_break()

# ==================== RESPUESTAS A PREGUNTAS GUIA ====================
doc.add_heading("Trabajo Final", level=1)
doc.add_heading("Respuestas a preguntas guia", level=2)

preguntas = [
    ("Pregunta 01: ¿Cuales son los principales tramites que generan mas retrasos y frustracion entre los ciudadanos?",
     "Los tramites que requieren revision de varias areas, documentos adjuntos o inspecciones tecnicas: "
     "licencias de funcionamiento, permisos de construccion, constancias de posesion, reclamos "
     "ciudadanos y solicitudes de acceso a informacion publica."),
    ("Pregunta 02: ¿Que datos historicos son necesarios para entrenar el modelo de Machine Learning?",
     "Se necesitan: tipo de tramite, fecha de ingreso, area responsable, cantidad de documentos, "
     "documentos completos (si/no), numero de observaciones, tiempo de atencion real, cantidad "
     "de derivaciones y estado final del tramite."),
    ("Pregunta 03: ¿Que metricas se utilizaran para evaluar la efectividad del sistema?",
     "Metricas tecnicas del modelo: accuracy, precision, recall, F1-score y matriz de confusion. "
     "Metricas operativas: tiempo promedio de atencion, porcentaje de tramites retrasados, "
     "reduccion de errores y satisfaccion ciudadana."),
    ("Pregunta 04: ¿Como se garantizara la aceptacion y uso del nuevo sistema por parte del personal?",
     "Mediante capacitaciones practicas, manuales de usuario, pruebas piloto con usuarios reales, "
     "acompanamiento tecnico continuo y adaptacion del sistema a los flujos de trabajo existentes."),
    ("Pregunta 05: ¿Que mecanismos de feedback se estableceran para mejorar el sistema?",
     "Encuestas de satisfaccion al ciudadano, buzon de sugerencias interno, reportes de errores, "
     "reuniones periodicas con el personal municipal y analisis de reclamos para identificar "
     "oportunidades de mejora."),
]
for pregunta, respuesta in preguntas:
    p = doc.add_paragraph()
    run = p.add_run(pregunta)
    run.bold = True
    run.font.size = Pt(11)
    doc.add_paragraph(respuesta)
doc.add_page_break()

# ==================== 2. PLANIFICACION ====================
doc.add_heading("2. PLANIFICACION DEL TRABAJO", level=1)
doc.add_heading("Cronograma de actividades", level=2)
table = doc.add_table(rows=9, cols=6)
table.style = "Light Grid Accent 1"
headers = ["N°", "ACTIVIDADES", "Sem 1", "Sem 2", "Sem 3", "Sem 4"]
for i, h in enumerate(headers):
    table.cell(0, i).text = h
actividades = [
    ("1", "Analisis del problema y definicion del proyecto", "X", "", "", ""),
    ("2", "Diseno de modulos, flujo y arquitectura", "", "X", "", ""),
    ("3", "Creacion de dataset y entrenamiento del modelo ML", "", "", "X", ""),
    ("4", "Desarrollo del prototipo web (Flask)", "", "", "X", "X"),
    ("5", "Integracion del modelo predictivo", "", "", "", "X"),
    ("6", "Pruebas, capturas y ajustes finales", "", "", "", "X"),
    ("7", "Redaccion del informe final", "", "", "X", "X"),
    ("8", "Preparacion de presentacion", "", "", "", "X"),
]
for i, row_data in enumerate(actividades, 1):
    for j, val in enumerate(row_data):
        table.cell(i, j).text = val

doc.add_paragraph()
doc.add_heading("Lista de recursos necesarios", level=2)
doc.add_paragraph()
p = doc.add_paragraph()
run = p.add_run("1. MAQUINAS Y EQUIPOS"); run.bold = True; run.font.size = Pt(11)
table = doc.add_table(rows=3, cols=2)
table.style = "Light Grid Accent 1"
for i, (a, b) in enumerate([("Descripcion", "Cantidad"), ("Laptop/PC con 8GB RAM minimo", "1"), ("Servidor local para pruebas", "1")]):
    table.cell(i, 0).text = a; table.cell(i, 1).text = b

doc.add_paragraph()
p = doc.add_paragraph()
run = p.add_run("2. HERRAMIENTAS E INSTRUMENTOS"); run.bold = True; run.font.size = Pt(11)
table = doc.add_table(rows=8, cols=2)
table.style = "Light Grid Accent 1"
for i, (a, b) in enumerate([("Descripcion", "Cantidad"), ("Python 3.12", "1"), ("Visual Studio Code", "1"),
    ("Flask (framework web)", "1"), ("SQLite (base de datos)", "1"), ("Scikit-learn (ML)", "1"),
    ("Git (control de versiones)", "1"), ("Chart.js (graficos)", "1")]):
    table.cell(i, 0).text = a; table.cell(i, 1).text = b

doc.add_paragraph()
p = doc.add_paragraph()
run = p.add_run("3. MATERIALES E INSUMOS"); run.bold = True; run.font.size = Pt(11)
table = doc.add_table(rows=4, cols=2)
table.style = "Light Grid Accent 1"
for i, (a, b) in enumerate([("Descripcion", "Cantidad"), ("Documento del caso practico", "1"),
    ("Plantilla del informe SENATI", "1"), ("Acceso a internet", "1")]):
    table.cell(i, 0).text = a; table.cell(i, 1).text = b
doc.add_page_break()

# ==================== 3. DECIDIR PROPUESTA ====================
doc.add_heading("3. DECIDIR PROPUESTA", level=1)
doc.add_heading("Describe la propuesta determinada para la solucion del caso practico", level=2)
p = doc.add_paragraph()
run = p.add_run("PROPUESTA DE SOLUCION"); run.bold = True; run.font.size = Pt(13)

doc.add_heading("Paso 1: Configuracion del entorno", level=3)
doc.add_paragraph(
    "Instale Python 3.12 y cree un entorno virtual. Luego instale las librerias: "
    "flask, flask-login, scikit-learn, pandas, numpy, fpdf2, openpyxl, python-docx."
)

doc.add_heading("Paso 2: Creacion de la base de datos", level=3)
doc.add_paragraph(
    "Disene 7 tablas en SQLite: ciudadano, tramite, usuario, area, documento, "
    "notificacion, historial_tramite y prediccion_ml. SQLite fue elegido por ser "
    "ligero y no requerir instalacion de servidores adicionales."
)

doc.add_heading("Paso 3: Generacion del dataset para ML", level=3)
doc.add_paragraph(
    "Cree el script generar_dataset.py que genera 200 registros sinteticos con "
    "variables como tipo de tramite, area responsable, documentos completos, "
    "dias transcurridos y numero de derivaciones. La variable objetivo es el "
    "riesgo de retraso: Bajo, Medio o Alto. Los datos se guardaron en "
    "tramites_historicos.csv."
)

doc.add_heading("Paso 4: Entrenamiento del modelo Random Forest", level=3)
doc.add_paragraph(
    "Cargue el dataset con pandas, codifique las variables categoricas con "
    "LabelEncoder, separe en entrenamiento (80%) y prueba (20%), y entrene un "
    "RandomForestClassifier con 100 arboles. El modelo alcanzo aproximadamente "
    "85% de accuracy. Guarde el modelo con joblib.dump() para usarlo en la web."
)

doc.add_heading("Paso 5: Desarrollo del prototipo web con Flask", level=3)
doc.add_paragraph("Implemente las siguientes funcionalidades:")

items = [
    "Login con 3 roles: administrador, mesa de partes, trabajador de area.",
    "Dashboard con graficos Chart.js: donut de riesgo, barras verticales de estado, barras horizontales por area.",
    "Registro de tramites con prediccion automatica de riesgo al guardar.",
    "Listado de tramites con paginacion (15 por pagina) y alerta de vencimiento en filas activas.",
    "Exportacion a PDF con fpdf2 (reporte general y detalle por tramite).",
    "Exportacion a Excel con openpyxl.",
    "Modo oscuro completo con variables CSS, toggle en layout.html y persistencia en localStorage.",
    "Toggle de modo oscuro tambien en la landing page publica.",
]
for item in items:
    doc.add_paragraph(item, style="List Bullet")

doc.add_heading("Paso 6: Integracion del modelo en el flujo", level=3)
doc.add_paragraph(
    "Al registrar un tramite, el sistema toma automaticamente los datos "
    "(tipo, area, documentos completos, etc.), los pasa por el modelo cargado "
    "con joblib.load(), obtiene la prediccion y la guarda en prediccion_ml. "
    "La prioridad se muestra con colores: rojo (Alto), amarillo (Medio), verde (Bajo)."
)

doc.add_heading("Paso 7: Simulacion de alertas", level=3)
doc.add_paragraph(
    "Al cambiar el estado de un tramite, el sistema genera automaticamente "
    "un registro en la tabla notificacion, simulando el envio de alerta al ciudadano."
)

doc.add_heading("Paso 8: Pruebas", level=3)
doc.add_paragraph(
    "Probe el sistema con 3 usuarios: admin/admin123 (admin), mesa/mesa123 "
    "(mesa_partes), obras/obras123 (trabajador_area). Verifique roles, "
    "predicciones y exportacion de reportes."
)
doc.add_page_break()

# ==================== 4. EJECUTAR ====================
doc.add_heading("4. EJECUTAR", level=1)
doc.add_paragraph(
    "Resolver el caso practico, utilizando como referencia el problema propuesto y "
    "las preguntas guia proporcionadas para orientar el desarrollo."
)
doc.add_paragraph(
    "Fundamentar sus propuestas en los conocimientos adquiridos a lo largo del "
    "curso, aplicando lo aprendido en las tareas y operaciones descritas en los "
    "contenidos curriculares."
)

doc.add_heading("INSTRUCCIONES", level=3)
doc.add_paragraph(
    "Ser lo mas explicito posible. Los graficos ayudan a transmitir mejor "
    "las ideas. Tomar en cuenta los aspectos de calidad, medio ambiente y SHI."
)

doc.add_heading("OPERACIONES / PASOS / SUBPASOS", level=3)

table = doc.add_table(rows=9, cols=3)
table.style = "Light Grid Accent 1"
table.cell(0, 0).text = "OPERACIONES / PASOS / SUBPASOS"
table.cell(0, 1).text = "NORMAS TECNICAS - ESTANDARES"
table.cell(0, 2).text = "SEGURIDAD / MEDIO AMBIENTE"

pasos = [
    ("1. Instalar Python y entorno virtual",
     "Usar Python 3.12+ oficial. Entorno virtual con 'python -m venv venv'.",
     "Descargar solo de fuentes oficiales (python.org)."),
    ("2. Instalar librerias",
     "Usar pip. Mantener requirements.txt actualizado.",
     "Verificar compatibilidad de versiones."),
    ("3. Crear base de datos SQLite",
     "Diseno normalizado (3FN). Tablas con claves primarias y foraneas.",
     "Respaldo periodico de la BD."),
    ("4. Generar dataset sintetico",
     "200+ registros con distribucion realista. Formato CSV.",
     "Datos ficticios, no usar datos reales de ciudadanos."),
    ("5. Entrenar modelo Random Forest",
     "80% entrenamiento, 20% prueba. Accuracy minima 75%.",
     "No compartir el modelo si contiene datos sensibles."),
    ("6. Desarrollar interfaz web Flask",
     "HTML semantico, CSS responsivo, JS validado.",
     "Pruebas de usabilidad con usuarios de prueba."),
    ("7. Integrar prediccion en el flujo",
     "Llamar al modelo al registrar tramite. Mostrar resultado claro.",
     "Manejar errores del modelo sin romper la interfaz."),
    ("8. Probar y documentar",
     "Probar todos los roles y funcionalidades. Tomar capturas.",
     "Documentar errores encontrados y soluciones."),
]
for i, (op, norma, seg) in enumerate(pasos, 1):
    table.cell(i, 0).text = op
    table.cell(i, 1).text = norma
    table.cell(i, 2).text = seg

doc.add_page_break()

# ==================== DIBUJO / ESQUEMA / DIAGRAMA ====================
doc.add_heading("DIBUJO / ESQUEMA / DIAGRAMA DE PROPUESTA", level=1)

doc.add_heading("Diagrama de flujo del tramite", level=2)
doc.add_paragraph(
    "Ciudadano presenta solicitud -> Mesa de partes registra -> Validar documentos -> "
    "Si incompletos: marcar observado y notificar -> Si completos: predecir riesgo con ML -> "
    "Asignar prioridad -> Derivar al area -> Revisar expediente -> "
    "Aprobado/Rechazado/Observado -> Notificacion final."
)

doc.add_heading("Diagrama de arquitectura del sistema", level=2)
doc.add_paragraph(
    "Usuario (Ciudadano / Personal) -> Aplicacion web Flask -> SQLite (base de datos) "
    "<-> Modelo Random Forest (ML) -> Reportes y Alertas simuladas."
)

doc.add_heading("Diseno de base de datos", level=2)
doc.add_paragraph("Tablas principales:")
for t in [
    "ciudadano (dni, nombres, apellidos, direccion, telefono, correo)",
    "tramite (codigo, tipo, fecha_ingreso, area, estado, prioridad, fecha_limite, ciudadano_id)",
    "usuario (username, password_hash, rol)",
    "documento (nombre, archivo, tramite_id)",
    "notificacion (mensaje, fecha, tramite_id)",
    "historial_tramite (tramite_id, estado_anterior, estado_nuevo, fecha)",
    "prediccion_ml (tramite_id, riesgo, probabilidad, fecha_prediccion)",
]:
    doc.add_paragraph(t, style="List Bullet")

doc.add_page_break()

# ==================== VERIFICACION ====================
doc.add_heading("TRABAJO FINAL", level=1)
doc.add_paragraph(
    "Verificar el cumplimiento de los procesos desarrollados en la propuesta de "
    "solucion del caso practico."
)

table = doc.add_table(rows=11, cols=3)
table.style = "Light Grid Accent 1"
table.cell(0, 0).text = "EVIDENCIAS"
table.cell(0, 1).text = "CUMPLE"
table.cell(0, 2).text = "NO CUMPLE"

checklist = [
    ("¿Se identifico claramente la problematica del caso practico?", "X", ""),
    ("¿Se desarrollo las condiciones de los requerimientos solicitados?", "X", ""),
    ("¿Se formularon respuestas claras y fundamentadas a todas las preguntas guia?", "X", ""),
    ("¿Se elaboro un cronograma claro de actividades a ejecutar?", "X", ""),
    ("¿Se identificaron y listaron los recursos necesarios?", "X", ""),
    ("¿Se ejecuto la propuesta de acuerdo con la planificacion y cronograma?", "X", ""),
    ("¿Se describieron todas las operaciones y pasos seguidos?", "X", ""),
    ("¿Se consideran las normativas tecnicas, de seguridad y medio ambiente?", "X", ""),
    ("¿La propuesta es pertinente con los requerimientos solicitados?", "X", ""),
    ("¿Se evaluo la viabilidad de la propuesta para un contexto real?", "X", ""),
]
for i, (ev, cumple, no_cumple) in enumerate(checklist, 1):
    table.cell(i, 0).text = ev
    table.cell(i, 1).text = cumple
    table.cell(i, 2).text = no_cumple

output_path = os.path.join(
    "C:\\SEMESTRE V\\proyecto_ml_municipalidad_yau",
    "INFORME_TRABAJO_FINAL.docx"
)
doc.save(output_path)
print(f"Documento completo guardado en: {output_path}")
