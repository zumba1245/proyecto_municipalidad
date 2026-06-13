# Sistema Inteligente de Gestion Documental y Priorizacion de Tramites Municipales con Machine Learning

Proyecto academico para el curso **Taller de Desarrollo de Aplicaciones con Machine Learning**.
**Alumna:** Andrea Zumba Shapiama — ID: 001617276

---

## 1. Descripcion del proyecto

Este proyecto implementa un prototipo web funcional para la **Municipalidad Provincial de Yau**.
Permite registrar tramites administrativos, hacer seguimiento de expedientes en tiempo real y usar
un modelo de **Machine Learning (Random Forest)** para predecir el riesgo de retraso de cada tramite.

El sistema incluye:

- **Landing page** publica con hero, caracteristicas, pasos y CTA.
- **Login con 3 roles**: administrador, mesa de partes, trabajador de area.
- **Dashboard** con graficos Chart.js (donut de riesgo, barras de estado, barras por area).
- **CRUD completo** de ciudadanos y tramites.
- **Prediccion automatica** de riesgo (Bajo, Medio, Alto) al registrar un tramite.
- **Paginacion** (15 por pagina) en listado de tramites.
- **Alertas de vencimiento** en filas activas ("Vence: YYYY-MM-DD").
- **Exportacion a PDF** (reporte general + detalle por tramite) con fpdf2.
- **Exportacion a Excel** con openpyxl.
- **Modo oscuro completo** con toggle, persistencia en localStorage y scrollbar adaptativa.
- **Simulacion de alertas** al ciudadano.
- **Eliminacion de tramites** (solo admin) con confirmacion y borrado en cascada.

---

## 2. Problema que resuelve

La municipalidad usa procesos manuales que generan:

- largas colas y demoras;
- errores frecuentes en el registro;
- perdida de documentos;
- falta de seguimiento en tiempo real;
- poca transparencia para el ciudadano;
- inexistencia de reportes para toma de decisiones;
- imposibilidad de identificar tramites urgentes.

El sistema automatiza todo el flujo y usa Machine Learning para priorizar expedientes.

---

## 3. Tecnologias utilizadas

| Herramienta | Proposito |
|-------------|-----------|
| Python 3.12 | Lenguaje principal |
| Flask + Flask-Login | Framework web y autenticacion |
| SQLite | Base de datos |
| Scikit-learn | Random Forest Classifier |
| Pandas | Manipulacion de datos |
| fpdf2 | Exportacion PDF |
| openpyxl | Exportacion Excel |
| Chart.js 4.x | Graficos en dashboard |
| Joblib | Persistencia del modelo ML |

---

## 4. Estructura del proyecto

```text
proyecto_ml_municipalidad_yau/
│
├── app.py                          # Aplicacion principal Flask
├── generar_dataset.py               # Genera 200 registros sinteticos
├── train_model.py                   # Entrena y guarda el modelo ML
├── requirements.txt                 # Dependencias
├── municipalidad_yau.db             # Base de datos SQLite
│
├── data/
│   └── tramites_historicos.csv      # Dataset ficticio para entrenar
│
├── models/
│   └── modelo_riesgo_tramites.pkl   # Modelo Random Forest entrenado
│
├── templates/
│   ├── landing.html                 # Pagina publica (hero, features, CTA)
│   ├── login.html                   # Inicio de sesion
│   ├── layout.html                  # Base con topbar, toggle oscuro, sidebar
│   ├── dashboard.html               # Dashboard con graficos
│   ├── tramites.html                # Listado paginado con alertas
│   ├── registro_tramite.html        # Formulario de nuevo tramite
│   ├── detalle_tramite.html         # Detalle con historial y prediccion
│   ├── reportes.html                # Reportes con botones PDF/Excel
│   ├── ciudadanos.html              # Gestion de ciudadanos
│   └── error.html                   # Pagina de error
│
├── static/
│   └── styles.css                   # Variables CSS, modo oscuro, scrollbar
│
└── docs/
    ├── arquitectura.md              # Diagrama de arquitectura
    └── diagrama_flujo.md            # Diagrama de flujo del tramite
```

---

## 5. Instalacion paso a paso

### Requisitos
- Python 3.10 o superior
- Git (opcional)

### Paso 1: Clonar o descargar

```bash
cd proyecto_ml_municipalidad_yau
```

### Paso 2: Crear entorno virtual

Windows:
```bash
python -m venv venv
venv\Scripts\activate
```

macOS/Linux:
```bash
python3 -m venv venv
source venv/bin/activate
```

### Paso 3: Instalar dependencias

```bash
pip install -r requirements.txt
```

### Paso 4: Generar dataset ficticio

```bash
python generar_dataset.py
```

### Paso 5: Entrenar modelo ML

```bash
python train_model.py
```

### Paso 6: Ejecutar aplicacion

```bash
python app.py
```

### Paso 7: Abrir en el navegador

```
http://127.0.0.1:5000
```

---

## 6. Usuarios de prueba

| Usuario | Contrasena | Rol |
|---------|-----------|-----|
| admin | admin123 | Administrador |
| mesa | mesa123 | Mesa de partes |
| obras | obras123 | Trabajador de area |
| catastro | catastro123 | Trabajador de area |

---

## 7. Explicacion del modelo de Machine Learning

### Algoritmo
**Random Forest Classifier** con 100 arboles de decision.

### Dataset
200 registros sinteticos generados con `generar_dataset.py`.

### Variables de entrada
- tipo de tramite
- area responsable
- documentos completos (si/no)
- dias transcurridos
- numero de derivaciones

### Variable de salida (objetivo)
- **Riesgo de retraso**: Bajo, Medio o Alto

### Entrenamiento
- 80% entrenamiento, 20% prueba
- Codificacion con LabelEncoder
- Accuracy alcanzada: ~85%
- Metrica adicional: F1-score, matriz de confusion

### Integracion
Al registrar un tramite, el sistema carga el modelo con `joblib.load()`,
extrae las caracteristicas del tramite, ejecuta la prediccion y guarda
el resultado en la tabla `prediccion_ml`. El riesgo se muestra con colores:
rojo (Alto), amarillo (Medio), verde (Bajo).

---

## 8. Funcionalidades destacadas

### Paginacion (15 por pagina)
El listado de tramites muestra 15 registros por pagina con navegacion
entre paginas, evitando sobrecargar la interfaz.

### Alerta de vencimiento
Las filas activas muestran "Vence: YYYY-MM-DD". Si la fecha limite
esta proxima o vencida, se resalta en rojo.

### Exportacion PDF
- `GET /reportes/pdf` — Reporte general de todos los tramites
- `GET /tramite/<id>/pdf` — Detalle individual con historial y prediccion

### Exportacion Excel
- `GET /reportes/excel` — Reporte general en formato .xlsx

### Modo oscuro
- Variables CSS en `:root` y `[data-theme="dark"]`
- Toggle en layout.html con icono ☀️/🌙
- Persistencia en localStorage
- Scrollbar personalizada que se adapta al tema
- Boton flotante independiente en landing.html

### Dashboard con Chart.js
- Grafico donut: distribucion de riesgo (Bajo/Medio/Alto)
- Grafico barras verticales: tramites por estado
- Grafico barras horizontales: tramites por area

---

## 9. Funcionamiento del sistema

### Flujo de un tramite

1. Ciudadano presenta solicitud
2. Mesa de partes registra el tramite en el sistema
3. El sistema valida documentos
4. Si faltan documentos -> se marca observado y se notifica
5. Si esta completo -> el modelo ML predice el riesgo
6. Se asigna prioridad (Alta si riesgo alto, Normal si no)
7. Se deriva al area responsable
8. El area revisa y cambia el estado
9. Se notifica al ciudadano el resultado final

### Estados del tramite
Registrado -> En revision -> Derivado -> Observado / En proceso -> Aprobado / Rechazado -> Finalizado

---

## 10. Base de datos

Tablas en SQLite (`municipalidad_yau.db`):

| Tabla | Descripcion |
|-------|-------------|
| ciudadano | DNI, nombres, apellidos, direccion, telefono, correo |
| tramite | Codigo, tipo, fecha, area, estado, prioridad, fecha_limite |
| usuario | Username, password_hash, rol |
| area | Nombre, descripcion |
| documento | Nombre, archivo adjunto |
| notificacion | Mensaje, fecha, estado del envio |
| historial_tramite | Cambios de estado con fecha |
| prediccion_ml | Riesgo, probabilidad, fecha de prediccion |

---

## 11. Capturas del sistema

(Incluir aqui capturas de pantalla del login, dashboard, listado de tramites,
reportes y modo oscuro)

---

## 12. Mejoras futuras

- Notificaciones reales por correo electronico o WhatsApp
- Carga real de documentos PDF/imagenes
- Integracion con RENIEC para validacion de DNI
- Dashboard con filtros avanzados y exportacion a graficos
- Migracion a PostgreSQL para produccion
- Despliegue en servidor cloud (Render, Railway, etc.)
- Firma digital de expedientes
