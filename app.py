"""
Sistema inteligente de gestión documental y priorización de trámites municipales.

Proyecto académico para el curso Taller de Desarrollo de Aplicaciones con Machine Learning.

Ejecución:
    python generar_dataset.py
    python train_model.py
    python app.py

Luego abrir:
    http://127.0.0.1:5000
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from functools import wraps
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from flask import Flask, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from generar_dataset import generar_dataset
from train_model import entrenar_modelo

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "municipalidad_yau.db"
MODEL_PATH = BASE_DIR / "models" / "modelo_riesgo_tramites.pkl"
DATA_PATH = BASE_DIR / "data" / "tramites_historicos.csv"
UPLOAD_DIR = BASE_DIR / "static" / "uploads"

app = Flask(__name__)
app.secret_key = "cambiar-esta-clave-en-produccion"

# ─── Decoradores ───────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            flash("Debe iniciar sesion para acceder.", "error")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

def rol_requerido(*roles):
    def decorator(f):
        @wraps(f)
        @login_required
        def decorated(*args, **kwargs):
            if session.get("rol") not in roles:
                flash("No tiene permisos para acceder a esta seccion.", "error")
                return redirect(url_for("index"))
            return f(*args, **kwargs)
        return decorated
    return decorator

# ─── Constantes ────────────────────────────────────────────────────────

CARGAS = ["Baja", "Media", "Alta"]
ESTADOS = ["Registrado", "En revision", "Derivado", "Observado", "En proceso", "Aprobado", "Rechazado", "Finalizado", "Vencido"]
ESTADOS_FINALES = ["Aprobado", "Rechazado", "Finalizado", "Vencido"]
ROLES = ["admin", "mesa_partes", "trabajador_area", "ciudadano"]

# ─── Base de datos ─────────────────────────────────────────────────────

def conectar_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def inicializar_db():
    with conectar_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                rol TEXT NOT NULL,
                dni TEXT,
                nombres TEXT,
                telefono TEXT,
                correo TEXT,
                activo INTEGER NOT NULL DEFAULT 1
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS ciudadanos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                dni TEXT NOT NULL UNIQUE,
                nombres TEXT NOT NULL,
                telefono TEXT,
                correo TEXT,
                direccion TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tramites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo TEXT NOT NULL UNIQUE,
                ciudadano_id INTEGER NOT NULL,
                tipo_tramite TEXT NOT NULL,
                area TEXT NOT NULL,
                documentos_completos TEXT NOT NULL,
                num_derivaciones INTEGER NOT NULL,
                dias_transcurridos INTEGER NOT NULL,
                carga_area TEXT NOT NULL,
                riesgo_retraso TEXT NOT NULL,
                probabilidad REAL NOT NULL,
                prioridad TEXT NOT NULL,
                estado TEXT NOT NULL,
                observaciones TEXT,
                derivado_a TEXT,
                fecha_registro TEXT NOT NULL,
                fecha_finalizacion TEXT,
                dias_atencion INTEGER,
                fecha_limite TEXT,
                FOREIGN KEY (ciudadano_id) REFERENCES ciudadanos(id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS historial (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tramite_id INTEGER NOT NULL,
                estado_anterior TEXT,
                estado_nuevo TEXT NOT NULL,
                comentario TEXT,
                fecha TEXT NOT NULL,
                FOREIGN KEY (tramite_id) REFERENCES tramites(id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS notificaciones (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tramite_id INTEGER NOT NULL,
                mensaje TEXT NOT NULL,
                leida INTEGER NOT NULL DEFAULT 0,
                fecha TEXT NOT NULL,
                FOREIGN KEY (tramite_id) REFERENCES tramites(id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS documentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tramite_id INTEGER NOT NULL,
                nombre_archivo TEXT NOT NULL,
                ruta_archivo TEXT NOT NULL,
                fecha_subida TEXT NOT NULL,
                FOREIGN KEY (tramite_id) REFERENCES tramites(id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS satisfaccion (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tramite_id INTEGER NOT NULL UNIQUE,
                puntuacion INTEGER NOT NULL CHECK(puntuacion BETWEEN 1 AND 5),
                comentario TEXT,
                fecha TEXT NOT NULL,
                FOREIGN KEY (tramite_id) REFERENCES tramites(id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS config_tipos_tramite (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL UNIQUE,
                activo INTEGER NOT NULL DEFAULT 1
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS config_areas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL UNIQUE,
                activo INTEGER NOT NULL DEFAULT 1
            )
        """)
        conn.commit()

def inicializar_datos():
    with conectar_db() as conn:
        admin = conn.execute("SELECT id FROM usuarios WHERE username = ?", ("admin",)).fetchone()
        if not admin:
            conn.execute(
                "INSERT INTO usuarios (username, password, rol, nombres) VALUES (?, ?, ?, ?)",
                ("admin", generate_password_hash("admin123"), "admin", "Administrador del sistema"),
            )
        for t in ["Licencia de funcionamiento", "Permiso de construccion", "Constancia de posesion",
                   "Certificado de residencia", "Reclamo ciudadano", "Acceso a informacion publica",
                   "Pago de arbitrios", "Permiso para evento"]:
            if not conn.execute("SELECT id FROM config_tipos_tramite WHERE nombre = ?", (t,)).fetchone():
                conn.execute("INSERT INTO config_tipos_tramite (nombre) VALUES (?)", (t,))
        for a in ["Mesa de partes", "Desarrollo economico", "Obras privadas",
                   "Catastro", "Atencion al ciudadano", "Asesoria legal"]:
            if not conn.execute("SELECT id FROM config_areas WHERE nombre = ?", (a,)).fetchone():
                conn.execute("INSERT INTO config_areas (nombre) VALUES (?)", (a,))
        conn.commit()

def obtener_tipos_tramite() -> list[str]:
    with conectar_db() as conn:
        return [f["nombre"] for f in conn.execute(
            "SELECT nombre FROM config_tipos_tramite WHERE activo = 1 ORDER BY nombre"
        ).fetchall()]

def obtener_areas() -> list[str]:
    with conectar_db() as conn:
        return [f["nombre"] for f in conn.execute(
            "SELECT nombre FROM config_areas WHERE activo = 1 ORDER BY nombre"
        ).fetchall()]

# Inicializar BD y datos antes de cargar constantes desde la BD
inicializar_db()
inicializar_datos()

TIPOS_TRAMITE = obtener_tipos_tramite()
AREAS = obtener_areas()

# ─── Modelo ML ─────────────────────────────────────────────────────────

def asegurar_modelo():
    if not DATA_PATH.exists():
        DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
        generar_dataset().to_csv(DATA_PATH, index=False, encoding="utf-8")
    if not MODEL_PATH.exists():
        entrenar_modelo()
    return joblib.load(MODEL_PATH)

modelo_ml = None

def obtener_modelo():
    global modelo_ml
    if modelo_ml is None:
        modelo_ml = asegurar_modelo()
    return modelo_ml

def predecir_riesgo(datos: dict[str, Any]) -> tuple[str, float]:
    modelo = obtener_modelo()
    entrada = pd.DataFrame([{
        "tipo_tramite": datos["tipo_tramite"],
        "area": datos["area"],
        "documentos_completos": datos["documentos_completos"],
        "num_derivaciones": int(datos["num_derivaciones"]),
        "dias_transcurridos": int(datos["dias_transcurridos"]),
        "carga_area": datos["carga_area"],
    }])
    riesgo = str(modelo.predict(entrada)[0])
    probabilidad = 0.0
    if hasattr(modelo, "predict_proba"):
        clases = list(modelo.classes_)
        probabilidades = modelo.predict_proba(entrada)[0]
        probabilidad = float(probabilidades[clases.index(riesgo)])
    return riesgo, probabilidad

def prioridad_desde_riesgo(riesgo: str) -> str:
    return {"Alto": "Alta", "Medio": "Media", "Bajo": "Baja"}.get(riesgo, "Media")

def crear_notificacion(tramite_id: int, mensaje: str):
    with conectar_db() as conn:
        conn.execute(
            "INSERT INTO notificaciones (tramite_id, mensaje, fecha) VALUES (?, ?, ?)",
            (tramite_id, mensaje, datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()

MENSAJES_NOTIFICACION = {
    "Registrado": "Su tramite ha sido registrado correctamente y esta pendiente de revision.",
    "En revision": "Su tramite esta siendo revisado por el area responsable.",
    "Derivado": "Su tramite ha sido derivado al area correspondiente para su atencion.",
    "Observado": "Su tramite ha sido observado. Revise las observaciones.",
    "Aprobado": "Felicitaciones! Su tramite ha sido aprobado exitosamente.",
    "Rechazado": "Su tramite ha sido rechazado. Acercarse a Mesa de Partes.",
    "Finalizado": "Su tramite ha sido finalizado. Gracias por confiar en la Municipalidad.",
}

def crear_codigo_expediente() -> str:
    return f"YAU-{datetime.now().strftime('%Y%m%d%H%M%S')}"

DIAS_ESTIMADOS_POR_TRAMITE = {
    "Certificado de residencia": 3,
    "Pago de arbitrios": 5,
    "Reclamo ciudadano": 7,
    "Acceso a informacion publica": 10,
    "Permiso para evento": 10,
    "Constancia de posesion": 15,
    "Licencia de funcionamiento": 20,
    "Permiso de construccion": 30,
}

def calcular_fecha_limite(tipo_tramite: str, fecha_registro: str) -> str:
    dias = DIAS_ESTIMADOS_POR_TRAMITE.get(tipo_tramite, 15)
    fecha = datetime.strptime(fecha_registro, "%Y-%m-%d %H:%M:%S")
    from datetime import timedelta
    return (fecha + timedelta(days=dias)).strftime("%Y-%m-%d")

# ─── Contexto global ───────────────────────────────────────────────────

@app.context_processor
def inject_global():
    ctx = dict(sesion=session, notificaciones_no_leidas=0)
    if "user_id" in session:
        try:
            with conectar_db() as conn:
                ctx["notificaciones_no_leidas"] = conn.execute(
                    "SELECT COUNT(*) AS total FROM notificaciones WHERE leida = 0"
                ).fetchone()["total"]
        except Exception:
            pass
    return ctx

# ─── Autenticacion ─────────────────────────────────────────────────────

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        with conectar_db() as conn:
            user = conn.execute(
                "SELECT * FROM usuarios WHERE username = ? AND activo = 1", (username,)
            ).fetchone()
        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["rol"] = user["rol"]
            session["nombres"] = user["nombres"]
            flash(f"Bienvenido {user['nombres'] or user['username']}.", "success")
            return redirect(url_for("index"))
        flash("Usuario o contrasena incorrectos.", "error")
        return redirect(url_for("login"))
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("Sesion cerrada.", "success")
    return redirect(url_for("login"))

@app.route("/perfil", methods=["GET", "POST"])
@login_required
def perfil():
    if request.method == "POST":
        nombres = request.form.get("nombres", "").strip()
        telefono = request.form.get("telefono", "").strip()
        correo = request.form.get("correo", "").strip()
        password = request.form.get("password", "").strip()
        with conectar_db() as conn:
            conn.execute(
                "UPDATE usuarios SET nombres = ?, telefono = ?, correo = ? WHERE id = ?",
                (nombres, telefono, correo, session["user_id"]),
            )
            if password:
                conn.execute(
                    "UPDATE usuarios SET password = ? WHERE id = ?",
                    (generate_password_hash(password), session["user_id"]),
                )
            conn.commit()
        session["nombres"] = nombres
        flash("Perfil actualizado.", "success")
        return redirect(url_for("perfil"))
    with conectar_db() as conn:
        user = conn.execute("SELECT * FROM usuarios WHERE id = ?", (session["user_id"],)).fetchone()
    return render_template("perfil.html", user=user)

# ─── Inicio / Bandeja ──────────────────────────────────────────────────

@app.route("/")
def index():
    if "user_id" not in session:
        return render_template("landing.html")
    rol = session["rol"]
    page = request.args.get("page", 1, type=int)
    per_page = 15
    offset = (page - 1) * per_page
    with conectar_db() as conn:
        if rol == "admin":
            total = conn.execute("SELECT COUNT(*) AS total FROM tramites").fetchone()["total"]
            tramites = conn.execute(
                "SELECT t.*, c.dni, c.nombres FROM tramites t "
                "JOIN ciudadanos c ON c.id = t.ciudadano_id ORDER BY t.id DESC LIMIT ? OFFSET ?",
                (per_page, offset),
            ).fetchall()
        elif rol == "mesa_partes":
            total = conn.execute(
                "SELECT COUNT(*) AS total FROM tramites WHERE estado IN ('Registrado', 'Derivado', 'Observado')"
            ).fetchone()["total"]
            tramites = conn.execute(
                "SELECT t.*, c.dni, c.nombres FROM tramites t "
                "JOIN ciudadanos c ON c.id = t.ciudadano_id "
                "WHERE t.estado IN ('Registrado', 'Derivado', 'Observado') "
                "ORDER BY t.id DESC LIMIT ? OFFSET ?", (per_page, offset),
            ).fetchall()
        elif rol == "trabajador_area":
            user_area = conn.execute(
                "SELECT nombres FROM usuarios WHERE id = ?", (session["user_id"],)
            ).fetchone()
            area_nombre = user_area["nombres"] if user_area else ""
            total_sql = "SELECT COUNT(*) AS total FROM tramites WHERE area = ? OR derivado_a = ?"
            total = conn.execute(total_sql, (area_nombre, area_nombre)).fetchone()["total"]
            tramites = conn.execute(
                "SELECT t.*, c.dni, c.nombres FROM tramites t "
                "JOIN ciudadanos c ON c.id = t.ciudadano_id "
                "WHERE t.area = ? OR t.derivado_a = ? "
                "ORDER BY t.id DESC LIMIT ? OFFSET ?", (area_nombre, area_nombre, per_page, offset),
            ).fetchall()
        elif rol == "ciudadano":
            user_dni = conn.execute(
                "SELECT dni FROM usuarios WHERE id = ?", (session["user_id"],)
            ).fetchone()
            dni = user_dni["dni"] if user_dni else None
            if dni:
                total = conn.execute(
                    "SELECT COUNT(*) AS total FROM tramites t JOIN ciudadanos c ON c.id = t.ciudadano_id WHERE c.dni = ?", (dni,)
                ).fetchone()["total"]
                tramites = conn.execute(
                    "SELECT t.*, c.nombres FROM tramites t "
                    "JOIN ciudadanos c ON c.id = t.ciudadano_id "
                    "WHERE c.dni = ? ORDER BY t.id DESC LIMIT ? OFFSET ?", (dni, per_page, offset),
                ).fetchall()
            else:
                tramites = []
                total = 0
        else:
            tramites = []
            total = 0
    total_pages = max(1, (total + per_page - 1) // per_page)
    return render_template("index.html", tramites=tramites, rol=rol,
                           page=page, total_pages=total_pages, total=total)

# ─── Portal ciudadano (consulta publica por DNI) ───────────────────────

@app.route("/consulta", methods=["GET", "POST"])
def consulta_ciudadano():
    resultados = []
    dni_busqueda = ""
    if request.method == "POST":
        dni_busqueda = request.form.get("dni", "").strip()
        with conectar_db() as conn:
            resultados = conn.execute(
                "SELECT t.*, c.nombres FROM tramites t "
                "JOIN ciudadanos c ON c.id = t.ciudadano_id "
                "WHERE c.dni = ? ORDER BY t.id DESC", (dni_busqueda,)
            ).fetchall()
        if not resultados:
            flash("No se encontraron tramites para ese DNI.", "error")
    return render_template("consulta_ciudadano.html", resultados=resultados, dni=dni_busqueda)

# ─── Registrar tramite (ciudadano - publico) ───────────────────────────

@app.route("/registrar-ciudadano", methods=["GET", "POST"])
def registrar_ciudadano():
    if request.method == "POST":
        dni = request.form.get("dni", "").strip()
        nombres = request.form.get("nombres", "").strip()
        telefono = request.form.get("telefono", "").strip()
        correo = request.form.get("correo", "").strip()
        direccion = request.form.get("direccion", "").strip()

        datos_tramite = {
            "tipo_tramite": request.form.get("tipo_tramite"),
            "area": request.form.get("area"),
            "documentos_completos": request.form.get("documentos_completos"),
            "num_derivaciones": request.form.get("num_derivaciones", 1),
            "dias_transcurridos": request.form.get("dias_transcurridos", 1),
            "carga_area": request.form.get("carga_area"),
        }

        if not dni or not nombres:
            flash("Debe ingresar DNI y nombres.", "error")
            return redirect(url_for("registrar_ciudadano"))

        riesgo, probabilidad = predecir_riesgo(datos_tramite)
        prioridad = prioridad_desde_riesgo(riesgo)
        codigo = crear_codigo_expediente()
        fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        fecha_limite = calcular_fecha_limite(datos_tramite["tipo_tramite"], fecha)

        with conectar_db() as conn:
            ciudadano = conn.execute("SELECT id FROM ciudadanos WHERE dni = ?", (dni,)).fetchone()
            if ciudadano:
                ciudadano_id = ciudadano["id"]
                conn.execute(
                    "UPDATE ciudadanos SET nombres = ?, telefono = ?, correo = ?, direccion = ? WHERE id = ?",
                    (nombres, telefono, correo, direccion, ciudadano_id),
                )
            else:
                ciudadano_id = conn.execute(
                    "INSERT INTO ciudadanos (dni, nombres, telefono, correo, direccion) VALUES (?, ?, ?, ?, ?)",
                    (dni, nombres, telefono, correo, direccion),
                ).lastrowid

            tramite_id = conn.execute("""
                INSERT INTO tramites (codigo, ciudadano_id, tipo_tramite, area, documentos_completos,
                    num_derivaciones, dias_transcurridos, carga_area, riesgo_retraso,
                    probabilidad, prioridad, estado, observaciones, fecha_registro, fecha_limite)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (codigo, ciudadano_id, datos_tramite["tipo_tramite"], datos_tramite["area"],
                  datos_tramite["documentos_completos"], int(datos_tramite["num_derivaciones"]),
                  int(datos_tramite["dias_transcurridos"]), datos_tramite["carga_area"],
                  riesgo, probabilidad, prioridad, "Registrado",
                  "Tramite registrado por el ciudadano via portal web.", fecha, fecha_limite)).lastrowid

            conn.execute("INSERT INTO historial (tramite_id, estado_anterior, estado_nuevo, comentario, fecha) VALUES (?, ?, ?, ?, ?)",
                         (tramite_id, None, "Registrado", "Registro realizado por el ciudadano.", fecha))
            conn.execute("INSERT INTO notificaciones (tramite_id, mensaje, fecha) VALUES (?, ?, ?)",
                         (tramite_id, MENSAJES_NOTIFICACION["Registrado"], fecha))
            conn.commit()

        flash(f"Tramite registrado con exito. Su codigo es {codigo}. Riesgo: {riesgo}.", "success")
        return redirect(url_for("consulta_ciudadano"))

    return render_template("registrar_ciudadano.html",
                           tipos_tramite=TIPOS_TRAMITE,
                           areas=AREAS,
                           cargas=CARGAS)


# ─── Registrar tramite (interno) ──────────────────────────────────────

@app.route("/registrar", methods=["GET", "POST"])
@rol_requerido("admin", "mesa_partes")
def registrar():
    if request.method == "POST":
        dni = request.form.get("dni", "").strip()
        nombres = request.form.get("nombres", "").strip()
        telefono = request.form.get("telefono", "").strip()
        correo = request.form.get("correo", "").strip()
        direccion = request.form.get("direccion", "").strip()

        datos_tramite = {
            "tipo_tramite": request.form.get("tipo_tramite"),
            "area": request.form.get("area"),
            "documentos_completos": request.form.get("documentos_completos"),
            "num_derivaciones": request.form.get("num_derivaciones", 1),
            "dias_transcurridos": request.form.get("dias_transcurridos", 1),
            "carga_area": request.form.get("carga_area"),
        }

        if not dni or not nombres:
            flash("Debe ingresar DNI y nombres del ciudadano.", "error")
            return redirect(url_for("registrar"))

        riesgo, probabilidad = predecir_riesgo(datos_tramite)
        prioridad = prioridad_desde_riesgo(riesgo)
        codigo = crear_codigo_expediente()
        fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        fecha_limite = calcular_fecha_limite(datos_tramite["tipo_tramite"], fecha)

        with conectar_db() as conn:
            ciudadano = conn.execute("SELECT id FROM ciudadanos WHERE dni = ?", (dni,)).fetchone()
            if ciudadano:
                ciudadano_id = ciudadano["id"]
                conn.execute(
                    "UPDATE ciudadanos SET nombres = ?, telefono = ?, correo = ?, direccion = ? WHERE id = ?",
                    (nombres, telefono, correo, direccion, ciudadano_id),
                )
            else:
                ciudadano_id = conn.execute(
                    "INSERT INTO ciudadanos (dni, nombres, telefono, correo, direccion) VALUES (?, ?, ?, ?, ?)",
                    (dni, nombres, telefono, correo, direccion),
                ).lastrowid

            tramite_id = conn.execute("""
                INSERT INTO tramites (codigo, ciudadano_id, tipo_tramite, area, documentos_completos,
                    num_derivaciones, dias_transcurridos, carga_area, riesgo_retraso,
                    probabilidad, prioridad, estado, observaciones, fecha_registro, fecha_limite)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (codigo, ciudadano_id, datos_tramite["tipo_tramite"], datos_tramite["area"],
                  datos_tramite["documentos_completos"], int(datos_tramite["num_derivaciones"]),
                  int(datos_tramite["dias_transcurridos"]), datos_tramite["carga_area"],
                  riesgo, probabilidad, prioridad, "Registrado",
                  "Tramite registrado y evaluado automaticamente por el modelo ML.", fecha, fecha_limite)).lastrowid

            conn.execute("INSERT INTO historial (tramite_id, estado_anterior, estado_nuevo, comentario, fecha) VALUES (?, ?, ?, ?, ?)",
                         (tramite_id, None, "Registrado", "Registro inicial del tramite.", fecha))
            conn.execute("INSERT INTO notificaciones (tramite_id, mensaje, fecha) VALUES (?, ?, ?)",
                         (tramite_id, MENSAJES_NOTIFICACION["Registrado"], fecha))
            conn.commit()

        flash(f"Tramite registrado con exito. Riesgo: {riesgo}. Prioridad: {prioridad}.", "success")
        return redirect(url_for("detalle_tramite", tramite_id=tramite_id))

    return render_template("registrar.html",
                           tipos_tramite=TIPOS_TRAMITE,
                           areas=AREAS,
                           cargas=CARGAS)

# ─── Editar tramite ────────────────────────────────────────────────────

@app.route("/tramite/<int:tramite_id>/editar", methods=["GET", "POST"])
@rol_requerido("admin", "mesa_partes")
def editar_tramite(tramite_id: int):
    with conectar_db() as conn:
        tramite = conn.execute(
            "SELECT t.*, c.dni, c.nombres, c.telefono, c.correo, c.direccion, c.id AS cid "
            "FROM tramites t JOIN ciudadanos c ON c.id = t.ciudadano_id WHERE t.id = ?",
            (tramite_id,),
        ).fetchone()
        if not tramite:
            flash("Tramite no encontrado.", "error")
            return redirect(url_for("index"))

    if request.method == "POST":
        dni = request.form.get("dni", "").strip()
        nombres = request.form.get("nombres", "").strip()
        telefono = request.form.get("telefono", "").strip()
        correo = request.form.get("correo", "").strip()
        direccion = request.form.get("direccion", "").strip()

        datos_tramite = {
            "tipo_tramite": request.form.get("tipo_tramite"),
            "area": request.form.get("area"),
            "documentos_completos": request.form.get("documentos_completos"),
            "num_derivaciones": request.form.get("num_derivaciones", 1),
            "dias_transcurridos": request.form.get("dias_transcurridos", 1),
            "carga_area": request.form.get("carga_area"),
        }

        if not dni or not nombres:
            flash("Debe ingresar DNI y nombres.", "error")
            return redirect(url_for("editar_tramite", tramite_id=tramite_id))

        riesgo, probabilidad = predecir_riesgo(datos_tramite)
        prioridad = prioridad_desde_riesgo(riesgo)
        fecha_limite = calcular_fecha_limite(datos_tramite["tipo_tramite"], tramite["fecha_registro"])

        with conectar_db() as conn:
            conn.execute(
                "UPDATE ciudadanos SET dni = ?, nombres = ?, telefono = ?, correo = ?, direccion = ? WHERE id = ?",
                (dni, nombres, telefono, correo, direccion, tramite["cid"]),
            )
            conn.execute("""
                UPDATE tramites SET tipo_tramite = ?, area = ?, documentos_completos = ?,
                    num_derivaciones = ?, dias_transcurridos = ?, carga_area = ?,
                    riesgo_retraso = ?, probabilidad = ?, prioridad = ?, fecha_limite = ?
                WHERE id = ?
            """, (datos_tramite["tipo_tramite"], datos_tramite["area"],
                  datos_tramite["documentos_completos"], int(datos_tramite["num_derivaciones"]),
                  int(datos_tramite["dias_transcurridos"]), datos_tramite["carga_area"],
                  riesgo, probabilidad, prioridad, fecha_limite, tramite_id))
            conn.commit()

        flash("Tramite actualizado correctamente. Nuevo riesgo: {}. Prioridad: {}.".format(riesgo, prioridad), "success")
        return redirect(url_for("detalle_tramite", tramite_id=tramite_id))

    return render_template("editar_tramite.html",
                           tramite=tramite,
                           tipos_tramite=TIPOS_TRAMITE,
                           areas=AREAS,
                           cargas=CARGAS)

# ─── Detalle de tramite ───────────────────────────────────────────────

@app.route("/tramite/<int:tramite_id>")
@login_required
def detalle_tramite(tramite_id: int):
    with conectar_db() as conn:
        tramite = conn.execute(
            "SELECT t.*, c.dni, c.nombres, c.telefono, c.correo, c.direccion "
            "FROM tramites t JOIN ciudadanos c ON c.id = t.ciudadano_id WHERE t.id = ?",
            (tramite_id,),
        ).fetchone()
        if not tramite:
            flash("Tramite no encontrado.", "error")
            return redirect(url_for("index"))
        historial = conn.execute(
            "SELECT * FROM historial WHERE tramite_id = ? ORDER BY id DESC", (tramite_id,)
        ).fetchall()
        notificaciones = conn.execute(
            "SELECT * FROM notificaciones WHERE tramite_id = ? ORDER BY id DESC", (tramite_id,)
        ).fetchall()
        documentos = conn.execute(
            "SELECT * FROM documentos WHERE tramite_id = ? ORDER BY id DESC", (tramite_id,)
        ).fetchall()
        veces_observado = conn.execute(
            "SELECT COUNT(*) AS total FROM historial WHERE tramite_id = ? AND estado_nuevo = 'Observado'",
            (tramite_id,),
        ).fetchone()["total"]
        satisfaccion = conn.execute(
            "SELECT * FROM satisfaccion WHERE tramite_id = ?", (tramite_id,)
        ).fetchone()
        areas = obtener_areas()

    return render_template("detalle.html", tramite=tramite, historial=historial,
                           notificaciones=notificaciones, documentos=documentos,
                           estados=ESTADOS, areas=areas, rol=session["rol"],
                           veces_observado=veces_observado, satisfaccion=satisfaccion)

# ─── Notificaciones ────────────────────────────────────────────────────

@app.route("/notificacion/<int:notif_id>/leer", methods=["POST"])
@login_required
def marcar_notificacion_leida(notif_id: int):
    with conectar_db() as conn:
        n = conn.execute("SELECT tramite_id FROM notificaciones WHERE id = ?", (notif_id,)).fetchone()
        if n:
            conn.execute("UPDATE notificaciones SET leida = 1 WHERE id = ?", (notif_id,))
            conn.commit()
            return redirect(url_for("detalle_tramite", tramite_id=n["tramite_id"]))
    return redirect(url_for("index"))

@app.route("/tramite/<int:tramite_id>/notificaciones/leer-todas", methods=["POST"])
@login_required
def marcar_todas_leidas(tramite_id: int):
    with conectar_db() as conn:
        conn.execute("UPDATE notificaciones SET leida = 1 WHERE tramite_id = ?", (tramite_id,))
        conn.commit()
    return redirect(url_for("detalle_tramite", tramite_id=tramite_id))

# ─── Cambiar estado ────────────────────────────────────────────────────

@app.route("/tramite/<int:tramite_id>/estado", methods=["POST"])
@rol_requerido("admin", "mesa_partes", "trabajador_area")
def cambiar_estado(tramite_id: int):
    nuevo_estado = request.form.get("estado")
    comentario = request.form.get("comentario", "").strip()
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with conectar_db() as conn:
        tramite = conn.execute("SELECT * FROM tramites WHERE id = ?", (tramite_id,)).fetchone()
        if not tramite:
            flash("Tramite no encontrado.", "error")
            return redirect(url_for("index"))
        estado_anterior = tramite["estado"]

        fecha_finalizacion = None
        dias_atencion = None
        if nuevo_estado in ESTADOS_FINALES and estado_anterior not in ESTADOS_FINALES:
            fecha_finalizacion = fecha
            fecha_reg = datetime.strptime(tramite["fecha_registro"], "%Y-%m-%d %H:%M:%S")
            fecha_fin = datetime.now()
            dias_atencion = (fecha_fin - fecha_reg).days

        conn.execute(
            "UPDATE tramites SET estado = ?, observaciones = ?, fecha_finalizacion = ?, dias_atencion = ? WHERE id = ?",
            (nuevo_estado, comentario, fecha_finalizacion, dias_atencion, tramite_id),
        )
        conn.execute("INSERT INTO historial (tramite_id, estado_anterior, estado_nuevo, comentario, fecha) VALUES (?, ?, ?, ?, ?)",
                     (tramite_id, estado_anterior, nuevo_estado, comentario, fecha))
        conn.commit()

    mensaje = MENSAJES_NOTIFICACION.get(nuevo_estado, f"Su tramite cambio al estado: {nuevo_estado}.")
    crear_notificacion(tramite_id, mensaje)
    flash("Estado actualizado. Se ha enviado una notificacion al ciudadano.", "success")
    return redirect(url_for("detalle_tramite", tramite_id=tramite_id))

# ─── Derivar tramite ───────────────────────────────────────────────────

@app.route("/tramite/<int:tramite_id>/derivar", methods=["POST"])
@rol_requerido("admin", "mesa_partes")
def derivar_tramite(tramite_id: int):
    area_destino = request.form.get("area_destino", "").strip()
    comentario = request.form.get("comentario", "").strip()
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with conectar_db() as conn:
        tramite = conn.execute("SELECT * FROM tramites WHERE id = ?", (tramite_id,)).fetchone()
        if not tramite:
            flash("Tramite no encontrado.", "error")
            return redirect(url_for("index"))
        estado_anterior = tramite["estado"]
        conn.execute("UPDATE tramites SET estado = 'Derivado', derivado_a = ?, area = ?, observaciones = ? WHERE id = ?",
                     (area_destino, area_destino, comentario, tramite_id))
        conn.execute("INSERT INTO historial (tramite_id, estado_anterior, estado_nuevo, comentario, fecha) VALUES (?, ?, ?, ?, ?)",
                     (tramite_id, estado_anterior, "Derivado", f"Derivado a {area_destino}: {comentario}", fecha))
        conn.commit()

    crear_notificacion(tramite_id, f"Su tramite ha sido derivado a {area_destino}.")
    flash(f"Tramite derivado a {area_destino}.", "success")
    return redirect(url_for("detalle_tramite", tramite_id=tramite_id))

# ─── Subir documentos ──────────────────────────────────────────────────

@app.route("/tramite/<int:tramite_id>/documentos/subir", methods=["POST"])
@login_required
def subir_documento(tramite_id: int):
    archivo = request.files.get("archivo")
    if not archivo or archivo.filename == "":
        flash("Debe seleccionar un archivo.", "error")
        return redirect(url_for("detalle_tramite", tramite_id=tramite_id))

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    nombre_seguro = f"{tramite_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}_{archivo.filename}"
    ruta = UPLOAD_DIR / nombre_seguro
    archivo.save(str(ruta))

    with conectar_db() as conn:
        conn.execute(
            "INSERT INTO documentos (tramite_id, nombre_archivo, ruta_archivo, fecha_subida) VALUES (?, ?, ?, ?)",
            (tramite_id, archivo.filename, f"static/uploads/{nombre_seguro}",
             datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        conn.commit()

    flash("Documento subido correctamente.", "success")
    return redirect(url_for("detalle_tramite", tramite_id=tramite_id))

# ─── Satisfaccion del ciudadano ──────────────────────────────────────────

@app.route("/tramite/<int:tramite_id>/satisfaccion", methods=["GET", "POST"])
@login_required
def satisfaccion(tramite_id: int):
    with conectar_db() as conn:
        tramite = conn.execute(
            "SELECT t.*, c.nombres FROM tramites t JOIN ciudadanos c ON c.id = t.ciudadano_id WHERE t.id = ?",
            (tramite_id,),
        ).fetchone()
        if not tramite:
            flash("Tramite no encontrado.", "error")
            return redirect(url_for("index"))
        existe = conn.execute("SELECT id FROM satisfaccion WHERE tramite_id = ?", (tramite_id,)).fetchone()

    if request.method == "POST":
        puntuacion = int(request.form.get("puntuacion", 0))
        comentario = request.form.get("comentario", "").strip()
        if puntuacion < 1 or puntuacion > 5:
            flash("Puntuacion debe ser entre 1 y 5.", "error")
            return redirect(url_for("satisfaccion", tramite_id=tramite_id))
        fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with conectar_db() as conn:
            if existe:
                conn.execute("UPDATE satisfaccion SET puntuacion = ?, comentario = ?, fecha = ? WHERE tramite_id = ?",
                             (puntuacion, comentario, fecha, tramite_id))
            else:
                conn.execute("INSERT INTO satisfaccion (tramite_id, puntuacion, comentario, fecha) VALUES (?, ?, ?, ?)",
                             (tramite_id, puntuacion, comentario, fecha))
            conn.commit()
        flash("Gracias por su evaluacion!", "success")
        return redirect(url_for("detalle_tramite", tramite_id=tramite_id))

    return render_template("satisfaccion.html", tramite=tramite, existe=existe)

# ─── Gestion de usuarios (admin) ────────────────────────────────────────

@app.route("/usuarios")
@rol_requerido("admin")
def listar_usuarios():
    with conectar_db() as conn:
        usuarios = conn.execute("SELECT * FROM usuarios ORDER BY id").fetchall()
    return render_template("usuarios.html", usuarios=usuarios, roles=ROLES)

@app.route("/usuarios/nuevo", methods=["GET", "POST"])
@rol_requerido("admin")
def nuevo_usuario():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        rol = request.form.get("rol")
        nombres = request.form.get("nombres", "").strip()
        dni = request.form.get("dni", "").strip()
        if not username or not password or not rol:
            flash("Username, contrasena y rol son obligatorios.", "error")
            return redirect(url_for("nuevo_usuario"))
        with conectar_db() as conn:
            if conn.execute("SELECT id FROM usuarios WHERE username = ?", (username,)).fetchone():
                flash("El username ya existe.", "error")
                return redirect(url_for("nuevo_usuario"))
            conn.execute(
                "INSERT INTO usuarios (username, password, rol, nombres, dni) VALUES (?, ?, ?, ?, ?)",
                (username, generate_password_hash(password), rol, nombres, dni),
            )
            conn.commit()
        flash("Usuario creado correctamente.", "success")
        return redirect(url_for("listar_usuarios"))
    return render_template("usuario_form.html", roles=ROLES, usuario=None)

@app.route("/usuarios/<int:user_id>/editar", methods=["GET", "POST"])
@rol_requerido("admin")
def editar_usuario(user_id: int):
    with conectar_db() as conn:
        usuario = conn.execute("SELECT * FROM usuarios WHERE id = ?", (user_id,)).fetchone()
        if not usuario:
            flash("Usuario no encontrado.", "error")
            return redirect(url_for("listar_usuarios"))
        if request.method == "POST":
            rol = request.form.get("rol")
            nombres = request.form.get("nombres", "").strip()
            dni = request.form.get("dni", "").strip()
            activo = 1 if request.form.get("activo") else 0
            conn.execute(
                "UPDATE usuarios SET rol = ?, nombres = ?, dni = ?, activo = ? WHERE id = ?",
                (rol, nombres, dni, activo, user_id),
            )
            password = request.form.get("password", "").strip()
            if password:
                conn.execute("UPDATE usuarios SET password = ? WHERE id = ?",
                             (generate_password_hash(password), user_id))
            conn.commit()
            flash("Usuario actualizado.", "success")
            return redirect(url_for("listar_usuarios"))
    return render_template("usuario_form.html", roles=ROLES, usuario=usuario)

@app.route("/usuarios/<int:user_id>/eliminar", methods=["POST"])
@rol_requerido("admin")
def eliminar_usuario(user_id: int):
    if user_id == session["user_id"]:
        flash("No puede eliminarse a si mismo.", "error")
        return redirect(url_for("listar_usuarios"))
    with conectar_db() as conn:
        conn.execute("DELETE FROM usuarios WHERE id = ?", (user_id,))
        conn.commit()
    flash("Usuario eliminado.", "success")
    return redirect(url_for("listar_usuarios"))

# ─── Configuracion (admin) ─────────────────────────────────────────────

@app.route("/configuracion", methods=["GET", "POST"])
@rol_requerido("admin")
def configuracion():
    with conectar_db() as conn:
        tipos = conn.execute("SELECT * FROM config_tipos_tramite ORDER BY id").fetchall()
        areas = conn.execute("SELECT * FROM config_areas ORDER BY id").fetchall()
    return render_template("configuracion.html", tipos=tipos, areas=areas)

@app.route("/configuracion/tipo-tramite/nuevo", methods=["POST"])
@rol_requerido("admin")
def nuevo_tipo_tramite():
    nombre = request.form.get("nombre", "").strip()
    if nombre:
        with conectar_db() as conn:
            conn.execute("INSERT OR IGNORE INTO config_tipos_tramite (nombre) VALUES (?)", (nombre,))
            conn.commit()
    return redirect(url_for("configuracion"))

@app.route("/configuracion/tipo-tramite/<int:id>/toggle", methods=["POST"])
@rol_requerido("admin")
def toggle_tipo_tramite(id: int):
    with conectar_db() as conn:
        item = conn.execute("SELECT activo FROM config_tipos_tramite WHERE id = ?", (id,)).fetchone()
        if item:
            conn.execute("UPDATE config_tipos_tramite SET activo = ? WHERE id = ?",
                         (0 if item["activo"] else 1, id))
            conn.commit()
    return redirect(url_for("configuracion"))

@app.route("/configuracion/area/nuevo", methods=["POST"])
@rol_requerido("admin")
def nueva_area():
    nombre = request.form.get("nombre", "").strip()
    if nombre:
        with conectar_db() as conn:
            conn.execute("INSERT OR IGNORE INTO config_areas (nombre) VALUES (?)", (nombre,))
            conn.commit()
    return redirect(url_for("configuracion"))

@app.route("/configuracion/area/<int:id>/toggle", methods=["POST"])
@rol_requerido("admin")
def toggle_area(id: int):
    with conectar_db() as conn:
        item = conn.execute("SELECT activo FROM config_areas WHERE id = ?", (id,)).fetchone()
        if item:
            conn.execute("UPDATE config_areas SET activo = ? WHERE id = ?",
                         (0 if item["activo"] else 1, id))
            conn.commit()
    return redirect(url_for("configuracion"))

# ─── Reportes ──────────────────────────────────────────────────────────

@app.route("/reportes")
@login_required
def reportes():
    with conectar_db() as conn:
        total = conn.execute("SELECT COUNT(*) AS total FROM tramites").fetchone()["total"]
        por_riesgo = conn.execute(
            "SELECT riesgo_retraso, COUNT(*) AS total FROM tramites GROUP BY riesgo_retraso"
        ).fetchall()
        por_estado = conn.execute(
            "SELECT estado, COUNT(*) AS total FROM tramites GROUP BY estado"
        ).fetchall()
        por_area = conn.execute(
            "SELECT area, COUNT(*) AS total FROM tramites GROUP BY area ORDER BY total DESC"
        ).fetchall()
        criticos = conn.execute(
            "SELECT t.*, c.nombres FROM tramites t JOIN ciudadanos c ON c.id = t.ciudadano_id "
            "WHERE riesgo_retraso = 'Alto' ORDER BY probabilidad DESC LIMIT 10"
        ).fetchall()
    with conectar_db() as conn:
        tiempo_promedio = conn.execute(
            "SELECT AVG(dias_atencion) AS prom FROM tramites WHERE dias_atencion IS NOT NULL"
        ).fetchone()["prom"]
        total_observados = conn.execute(
            "SELECT COUNT(*) AS total FROM historial WHERE estado_nuevo = 'Observado'"
        ).fetchone()["total"]
        satisfaccion_prom = conn.execute(
            "SELECT AVG(puntuacion) FROM satisfaccion"
        ).fetchone()[0]
    return render_template("reportes.html", total=total, por_riesgo=por_riesgo,
                           por_estado=por_estado, por_area=por_area, criticos=criticos,
                           tiempo_promedio=tiempo_promedio,
                           total_observados=total_observados,
                           satisfaccion_prom=satisfaccion_prom)

# ─── Dashboard ─────────────────────────────────────────────────────────

@app.route("/dashboard")
@login_required
def dashboard():
    with conectar_db() as conn:
        total = conn.execute("SELECT COUNT(*) AS total FROM tramites").fetchone()["total"]
        por_riesgo = conn.execute(
            "SELECT riesgo_retraso, COUNT(*) AS total FROM tramites GROUP BY riesgo_retraso"
        ).fetchall()
        por_estado = conn.execute(
            "SELECT estado, COUNT(*) AS total FROM tramites GROUP BY estado"
        ).fetchall()
        por_area = conn.execute(
            "SELECT area, COUNT(*) AS total FROM tramites GROUP BY area ORDER BY total DESC"
        ).fetchall()
        criticos = conn.execute(
            "SELECT t.*, c.nombres FROM tramites t JOIN ciudadanos c ON c.id = t.ciudadano_id "
            "WHERE riesgo_retraso = 'Alto' ORDER BY probabilidad DESC LIMIT 10"
        ).fetchall()
        probs = conn.execute(
            "SELECT AVG(probabilidad) AS prom, MIN(probabilidad) AS min, MAX(probabilidad) AS max "
            "FROM tramites WHERE riesgo_retraso = 'Alto'"
        ).fetchone()
        total_ciudadanos = conn.execute("SELECT COUNT(*) AS total FROM ciudadanos").fetchone()["total"]
        total_usuarios = conn.execute("SELECT COUNT(*) AS total FROM usuarios").fetchone()["total"]
        tiempo_promedio = conn.execute(
            "SELECT AVG(dias_atencion) AS prom FROM tramites WHERE dias_atencion IS NOT NULL"
        ).fetchone()["prom"]
        satisfaccion_prom = conn.execute(
            "SELECT AVG(s.puntuacion) AS prom FROM satisfaccion s"
        ).fetchone()["prom"]
        total_observados = conn.execute(
            "SELECT COUNT(*) AS total FROM historial WHERE estado_nuevo = 'Observado'"
        ).fetchone()["total"]
    return render_template("dashboard.html", total=total, por_riesgo=por_riesgo,
                           por_estado=por_estado, por_area=por_area, criticos=criticos,
                           probs=probs, total_ciudadanos=total_ciudadanos,
                           total_usuarios=total_usuarios,
                           tiempo_promedio=tiempo_promedio,
                           satisfaccion_prom=satisfaccion_prom,
                           total_observados=total_observados)

# ─── Eliminar tramite (solo admin) ─────────────────────────────────────

@app.route("/tramite/<int:tramite_id>/eliminar", methods=["POST"])
@rol_requerido("admin")
def eliminar_tramite(tramite_id: int):
    with conectar_db() as conn:
        tramite = conn.execute("SELECT codigo FROM tramites WHERE id = ?", (tramite_id,)).fetchone()
        if not tramite:
            flash("Tramite no encontrado.", "error")
            return redirect(url_for("index"))
        conn.execute("DELETE FROM notificaciones WHERE tramite_id = ?", (tramite_id,))
        conn.execute("DELETE FROM documentos WHERE tramite_id = ?", (tramite_id,))
        conn.execute("DELETE FROM historial WHERE tramite_id = ?", (tramite_id,))
        conn.execute("DELETE FROM satisfaccion WHERE tramite_id = ?", (tramite_id,))
        conn.execute("DELETE FROM tramites WHERE id = ?", (tramite_id,))
        conn.commit()
    flash(f"Tramite {tramite['codigo']} eliminado permanentemente.", "success")
    return redirect(url_for("index"))

# ─── Exportar PDF ───────────────────────────────────────────────────────

@app.route("/reportes/excel")
@login_required
def reportes_excel():
    with conectar_db() as conn:
        tramites = conn.execute("""
            SELECT t.codigo, c.dni, c.nombres, c.telefono, c.correo,
                   t.tipo_tramite, t.area, t.documentos_completos,
                   t.num_derivaciones, t.dias_transcurridos, t.carga_area,
                   t.riesgo_retraso, t.probabilidad, t.prioridad,
                   t.estado, t.observaciones, t.fecha_registro,
                   t.fecha_finalizacion, t.dias_atencion, t.fecha_limite
            FROM tramites t JOIN ciudadanos c ON c.id = t.ciudadano_id
            ORDER BY t.id DESC
        """).fetchall()

    import pandas as pd
    df = pd.DataFrame([dict(r) for r in tramites])
    from io import BytesIO
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Tramites')
    buf.seek(0)
    return buf.read(), 200, {
        "Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "Content-Disposition": f"attachment; filename=tramites_{datetime.now().strftime('%Y%m%d')}.xlsx",
    }

@app.route("/reportes/pdf")
@login_required
def reportes_pdf():
    with conectar_db() as conn:
        total = conn.execute("SELECT COUNT(*) AS total FROM tramites").fetchone()["total"]
        por_riesgo = conn.execute(
            "SELECT riesgo_retraso, COUNT(*) AS total FROM tramites GROUP BY riesgo_retraso"
        ).fetchall()
        por_estado = conn.execute(
            "SELECT estado, COUNT(*) AS total FROM tramites GROUP BY estado"
        ).fetchall()
        por_area = conn.execute(
            "SELECT area, COUNT(*) AS total FROM tramites GROUP BY area ORDER BY total DESC"
        ).fetchall()
        criticos = conn.execute(
            "SELECT t.*, c.nombres FROM tramites t JOIN ciudadanos c ON c.id = t.ciudadano_id "
            "WHERE riesgo_retraso = 'Alto' ORDER BY probabilidad DESC LIMIT 10"
        ).fetchall()
        tiempo_promedio = conn.execute(
            "SELECT AVG(dias_atencion) AS prom FROM tramites WHERE dias_atencion IS NOT NULL"
        ).fetchone()["prom"]
        satisfaccion_prom = conn.execute(
            "SELECT AVG(puntuacion) FROM satisfaccion"
        ).fetchone()[0]

    from fpdf import FPDF
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(text="Municipalidad Provincial de Yau", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.cell(text="Reporte de tramites - Generado: " + datetime.now().strftime("%Y-%m-%d %H:%M"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(8)

    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(text=f"Total de tramites: {total}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(text="Tramites por riesgo:", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    for r in por_riesgo:
        pdf.cell(text=f"  {r['riesgo_retraso']}: {r['total']}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(text="Tramites por estado:", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    for e in por_estado:
        pdf.cell(text=f"  {e['estado']}: {e['total']}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(text="Tramites por area:", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    for a in por_area:
        pdf.cell(text=f"  {a['area']}: {a['total']}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    if tiempo_promedio:
        pdf.cell(text=f"Tiempo promedio de atencion: {tiempo_promedio:.1f} dias", new_x="LMARGIN", new_y="NEXT")
    if satisfaccion_prom:
        pdf.cell(text=f"Satisfaccion promedio: {satisfaccion_prom:.1f}/5", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(6)

    if criticos:
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(text="Tramites criticos (Alto riesgo):", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 10)
        for c in criticos:
            pdf.cell(text=f"  {c['codigo']} - {c['nombres']} - {c['tipo_tramite']} ({c['probabilidad']*100:.0f}%)", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(10)
    pdf.set_font("Helvetica", "I", 9)
    pdf.cell(text="Sistema Inteligente de Tramites - ML", new_x="LMARGIN", new_y="NEXT")

    from io import BytesIO
    buf = BytesIO()
    pdf.output(buf)
    buf.seek(0)
    return buf.read(), 200, {
        "Content-Type": "application/pdf",
        "Content-Disposition": f"attachment; filename=reporte_tramites_{datetime.now().strftime('%Y%m%d')}.pdf",
    }


@app.route("/tramite/<int:tramite_id>/pdf")
@login_required
def tramite_pdf(tramite_id: int):
    with conectar_db() as conn:
        tramite = conn.execute(
            "SELECT t.*, c.dni, c.nombres, c.telefono, c.correo, c.direccion "
            "FROM tramites t JOIN ciudadanos c ON c.id = t.ciudadano_id WHERE t.id = ?",
            (tramite_id,),
        ).fetchone()
        if not tramite:
            flash("Tramite no encontrado.", "error")
            return redirect(url_for("index"))
        historial = conn.execute(
            "SELECT * FROM historial WHERE tramite_id = ? ORDER BY id DESC", (tramite_id,)
        ).fetchall()

    from fpdf import FPDF
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(text="Municipalidad Provincial de Yau", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(text="Detalle de tramite", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(8)

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(text=f"Codigo: {tramite['codigo']}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.set_font("Helvetica", "", 11)
    datos = [
        ("Ciudadano", tramite["nombres"]),
        ("DNI", tramite["dni"]),
        ("Tipo tramite", tramite["tipo_tramite"]),
        ("Area", tramite["area"]),
        ("Estado", tramite["estado"]),
        ("Riesgo", tramite["riesgo_retraso"]),
        ("Prioridad", tramite["prioridad"]),
        ("Probabilidad", f"{tramite['probabilidad']*100:.1f}%"),
        ("Documentos", tramite["documentos_completos"]),
        ("Fecha registro", tramite["fecha_registro"]),
        ("Fecha limite", tramite["fecha_limite"] or "-"),
    ]
    if tramite["fecha_finalizacion"]:
        datos.append(("Fecha finalizacion", tramite["fecha_finalizacion"]))
    if tramite["dias_atencion"]:
        datos.append(("Dias atencion", str(tramite["dias_atencion"])))

    for label, value in datos:
        pdf.cell(text=f"{label}: {value}", new_x="LMARGIN", new_y="NEXT")

    if historial:
        pdf.ln(6)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(text="Historial de cambios:", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 10)
        for h in historial:
            pdf.cell(text=f"  {h['fecha']} - {h['estado_anterior'] or '-'} -> {h['estado_nuevo']}", new_x="LMARGIN", new_y="NEXT")

    pdf.ln(10)
    pdf.set_font("Helvetica", "I", 9)
    pdf.cell(text="Sistema Inteligente de Tramites - ML", new_x="LMARGIN", new_y="NEXT")

    from io import BytesIO
    buf = BytesIO()
    pdf.output(buf)
    buf.seek(0)
    return buf.read(), 200, {
        "Content-Type": "application/pdf",
        "Content-Disposition": f"attachment; filename=tramite_{tramite['codigo']}.pdf",
    }


# ─── Inicio ────────────────────────────────────────────────────────────

if __name__ == "__main__":
    asegurar_modelo()
    app.run(debug=True)
