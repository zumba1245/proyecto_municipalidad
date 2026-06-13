import sqlite3
from werkzeug.security import generate_password_hash

conn = sqlite3.connect('municipalidad_yau.db')
conn.row_factory = sqlite3.Row

usuarios = [
    ('admin', 'admin123', 'admin', 'Administrador', ''),
    ('mesa', 'mesa123', 'mesa_partes', 'Mesa de partes', ''),
    ('obras', 'obras123', 'trabajador_area', 'Obras privadas', ''),
    ('catastro', 'catastro123', 'trabajador_area', 'Catastro', ''),
    ('ciudadano1', 'c1', 'ciudadano', 'Juan Perez', '71234567'),
    ('ciudadano2', 'c2', 'ciudadano', 'Maria Lopez', '72345678'),
]

for u in usuarios:
    exists = conn.execute('SELECT id FROM usuarios WHERE username = ?', (u[0],)).fetchone()
    if not exists:
        if u[4]:
            conn.execute('INSERT INTO usuarios (username, password, rol, nombres, dni) VALUES (?, ?, ?, ?, ?)', (u[0], generate_password_hash(u[1]), u[2], u[3], u[4]))
        else:
            conn.execute('INSERT INTO usuarios (username, password, rol, nombres) VALUES (?, ?, ?, ?)', (u[0], generate_password_hash(u[1]), u[2], u[3]))

conn.commit()

print("Usuarios creados:")
print("-" * 50)
for u in conn.execute('SELECT username, rol, nombres FROM usuarios').fetchall():
    print(f"  {u['rol']:20s} | {u['username']:15s}")
print()
print("Contrasenas:")
print("  admin:       admin123")
print("  mesa:        mesa123")
print("  obras:       obras123")
print("  catastro:    catastro123")
print("  ciudadano1:  c1")
print("  ciudadano2:  c2")
