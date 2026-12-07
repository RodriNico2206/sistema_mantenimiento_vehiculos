import sqlite3, hashlib, os, sys, shutil
from datetime import datetime

def obtener_ruta_db():
    """Obtiene la ruta correcta para la base de datos.
    
    Cuando la app está empaquetada con PyInstaller, usa el directorio
    donde está el ejecutable. En modo desarrollo, usa el directorio actual.
    """
    if getattr(sys, 'frozen', False):
        # Ejecutando como ejecutable empaquetado
        directorio_ejecutable = os.path.dirname(sys.executable)
    else:
        # Ejecutando en modo desarrollo
        directorio_ejecutable = os.path.dirname(os.path.abspath(__file__))
    
    return os.path.join(directorio_ejecutable, "mantenimiento_vehiculos.db")


class Database:
    def __init__(self, db_name=None):
        if db_name is None:
            db_name = obtener_ruta_db()
        self.conn = sqlite3.connect(db_name)
        self.create_tables()

    def create_tables(self):
        cursor = self.conn.cursor()

        # Tabla de usuarios
        cursor.execute(
            """
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            nombre TEXT NOT NULL,
            email TEXT,
            rol TEXT DEFAULT 'usuario',  -- 'admin' o 'usuario'
            activo INTEGER DEFAULT 1,
            fecha_creacion TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """
        )

        # Tabla de vehículos
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS vehiculos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                placa TEXT UNIQUE NOT NULL,
                marca TEXT NOT NULL,
                modelo TEXT NOT NULL,
                anio INTEGER,
                color TEXT,
                vin TEXT,
                kilometraje_actual INTEGER DEFAULT 0,
                cliente_id INTEGER,
                ruta_imagen TEXT,
                fecha_registro TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (cliente_id) REFERENCES clientes (id)
            )
        ''')

        # Migración: agregar columnas cliente_id y ruta_imagen si la tabla ya existía
        columnas = [col[1] for col in cursor.execute("PRAGMA table_info(vehiculos)").fetchall()]
        if "cliente_id" not in columnas:
            cursor.execute("ALTER TABLE vehiculos ADD COLUMN cliente_id INTEGER")
        if "ruta_imagen" not in columnas:
            cursor.execute("ALTER TABLE vehiculos ADD COLUMN ruta_imagen TEXT")

        # Tabla de servicios / mantenimientos
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS servicios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                vehiculo_id INTEGER NOT NULL,
                fecha_servicio TEXT NOT NULL,
                tipo_servicio TEXT NOT NULL,
                descripcion TEXT,
                kilometraje_aplicado INTEGER NOT NULL,
                kilometraje_proximo_servicio INTEGER NOT NULL,
                costo REAL DEFAULT 0,
                taller TEXT,
                notas TEXT,
                FOREIGN KEY (vehiculo_id) REFERENCES vehiculos (id)
            )
        ''')

        # Tabla de configuración
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS configuracion (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alerta_km_anticipacion INTEGER DEFAULT 500,
                iva_porcentaje REAL DEFAULT 21.0
            )
        ''')

        # Insertar configuración por defecto si no existe
        cursor.execute("SELECT COUNT(*) FROM configuracion")
        if cursor.fetchone()[0] == 0:
            cursor.execute(
                "INSERT INTO configuracion (alerta_km_anticipacion, iva_porcentaje) VALUES (?, ?)",
                (500, 21.0)
            )

        # Tabla de clientes
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS clientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                telefono TEXT,
                direccion TEXT,
                email TEXT,
                saldo_adeudado REAL DEFAULT 0,
                activo INTEGER DEFAULT 1,
                fecha_registro TEXT DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # Tabla de facturas
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS facturas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                numero_factura TEXT UNIQUE NOT NULL,
                cliente_id INTEGER NOT NULL,
                fecha TEXT NOT NULL,
                subtotal REAL DEFAULT 0,
                iva REAL DEFAULT 0,
                total REAL DEFAULT 0,
                estado TEXT DEFAULT 'pendiente',  -- pendiente, pagada, anulada
                fecha_vencimiento TEXT,
                notas TEXT,
                FOREIGN KEY (cliente_id) REFERENCES clientes (id)
            )
        ''')

        # Tabla de detalle de facturas
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS factura_detalle (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                factura_id INTEGER NOT NULL,
                servicio_id INTEGER,
                descripcion TEXT NOT NULL,
                cantidad INTEGER DEFAULT 1,
                precio_unitario REAL DEFAULT 0,
                subtotal REAL DEFAULT 0,
                FOREIGN KEY (factura_id) REFERENCES facturas (id),
                FOREIGN KEY (servicio_id) REFERENCES servicios (id)
            )
        ''')

        # Tabla de pagos
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS pagos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente_id INTEGER NOT NULL,
                factura_id INTEGER,
                monto REAL NOT NULL,
                fecha TEXT NOT NULL,
                metodo_pago TEXT DEFAULT 'efectivo',  -- efectivo, tarjeta, transferencia
                referencia TEXT,
                notas TEXT,
                FOREIGN KEY (cliente_id) REFERENCES clientes (id),
                FOREIGN KEY (factura_id) REFERENCES facturas (id)
            )
        ''')

        # Insertar usuario admin por defecto si no existe
        cursor.execute("SELECT COUNT(*) FROM usuarios")
        if cursor.fetchone()[0] == 0:
            password_hash = self.hash_password("admin123")
            cursor.execute(
                "INSERT INTO usuarios (username, password, nombre, email, rol) VALUES (?, ?, ?, ?, ?)",
                ("admin", password_hash, "Administrador", "admin@empresa.com", "admin")
            )

        self.conn.commit()

    def hash_password(self, password):
        """Encripta la contraseña usando SHA-256"""
        return hashlib.sha256(password.encode()).hexdigest()

    def verificar_usuario(self, username, password):
        """Verifica las credenciales del usuario y devuelve información completa"""
        cursor = self.conn.cursor()
        password_hash = self.hash_password(password)
        
        cursor.execute(
            "SELECT id, username, nombre, email, rol, activo FROM usuarios WHERE username = ? AND password = ? AND activo = 1",
            (username, password_hash)
        )
        
        return cursor.fetchone()

    def obtener_usuario_por_id(self, usuario_id):
        """Obtiene la información completa de un usuario por su ID"""
        return self.fetch_one("SELECT * FROM usuarios WHERE id = ?", (usuario_id,))

    def execute_query(self, query, params=()):
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        self.conn.commit()
        return cursor

    def fetch_all(self, query, params=()):
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        return cursor.fetchall()

    def fetch_one(self, query, params=()):
        cursor = self.conn.cursor()
        cursor.execute(query, params)
        return cursor.fetchone()

    def verificar_permisos_administrador(self, usuario_id):
        """Verifica si un usuario tiene permisos de administrador"""
        usuario = self.obtener_usuario_por_id(usuario_id)
        return usuario and usuario[5] == 'admin'  # índice 5 = rol

    def puede_crear_usuario(self, usuario_id):
        """Verifica si un usuario puede crear otros usuarios"""
        return self.verificar_permisos_administrador(usuario_id)

    def puede_editar_usuario(self, usuario_id, target_usuario_id):
        """Verifica permisos para editar usuarios"""
        if self.verificar_permisos_administrador(usuario_id):
            return True
        return usuario_id == target_usuario_id

    # ------------------------------------------------------------------ #
    # Estadísticas para el dashboard
    # ------------------------------------------------------------------ #
    def obtener_estadisticas_dashboard(self):
        """Retorna un diccionario con los totales principales del sistema"""
        stats = {}

        # Total de vehículos
        stats['total_vehiculos'] = self.fetch_one(
            "SELECT COUNT(*) FROM vehiculos"
        )[0]

        # Servicios del mes actual
        mes_actual = datetime.now().strftime("%Y-%m")
        stats['servicios_mes'] = self.fetch_one(
            "SELECT COUNT(*) FROM servicios WHERE fecha_servicio LIKE ?",
            (f"{mes_actual}%",)
        )[0]

        # Costo total de servicios del mes
        stats['costo_mes'] = self.fetch_one(
            "SELECT COALESCE(SUM(costo), 0) FROM servicios WHERE fecha_servicio LIKE ?",
            (f"{mes_actual}%",)
        )[0]

        # Total de clientes
        stats['total_clientes'] = self.fetch_one(
            "SELECT COUNT(*) FROM clientes"
        )[0]

        # Clientes deudores (saldo > 0)
        stats['clientes_deudores'] = self.fetch_one(
            "SELECT COUNT(*) FROM clientes WHERE saldo_adeudado > 0 AND activo = 1"
        )[0]

        # Saldo total adeudado
        stats['saldo_total_adeudado'] = self.fetch_one(
            "SELECT COALESCE(SUM(saldo_adeudado), 0) FROM clientes WHERE activo = 1"
        )[0]

        # Facturas pendientes
        stats['facturas_pendientes'] = self.fetch_one(
            "SELECT COUNT(*) FROM facturas WHERE estado = 'pendiente'"
        )[0]

        # Monto pendiente en facturas
        stats['monto_pendiente_facturas'] = self.fetch_one(
            "SELECT COALESCE(SUM(total), 0) FROM facturas WHERE estado = 'pendiente'"
        )[0]

        # Vehículos con servicio próximo (alerta de km)
        alerta = self.fetch_one(
            "SELECT alerta_km_anticipacion FROM configuracion WHERE id = 1"
        )
        alerta_km = alerta[0] if alerta else 500
        stats['vehiculos_alerta_servicio'] = self.fetch_one(
            """SELECT COUNT(*) FROM servicios s
               INNER JOIN vehiculos v ON s.vehiculo_id = v.id
               WHERE v.kilometraje_actual + ? >= s.kilometraje_proximo_servicio""",
            (alerta_km,)
        )[0]

        return stats

    # ------------------------------------------------------------------ #
    # CRUD de usuarios
    # ------------------------------------------------------------------ #
    def obtener_usuarios(self):
        """Retorna lista de todos los usuarios"""
        return self.fetch_all(
            "SELECT id, username, nombre, email, rol, activo, fecha_creacion FROM usuarios ORDER BY username"
        )

    def crear_usuario(self, username, password, nombre, email, rol, activo=1):
        """Crea un nuevo usuario. Retorna True si éxito, False si username ya existe"""
        try:
            password_hash = self.hash_password(password)
            self.execute_query(
                """INSERT INTO usuarios (username, password, nombre, email, rol, activo)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (username, password_hash, nombre, email, rol, activo)
            )
            return True
        except sqlite3.IntegrityError:
            return False

    def actualizar_usuario(self, usuario_id, nombre=None, email=None, rol=None, activo=None, password=None):
        """Actualiza campos de un usuario. Solo actualiza los campos proporcionados"""
        campos = []
        valores = []
        if nombre is not None:
            campos.append("nombre = ?"); valores.append(nombre)
        if email is not None:
            campos.append("email = ?"); valores.append(email)
        if rol is not None:
            campos.append("rol = ?"); valores.append(rol)
        if activo is not None:
            campos.append("activo = ?"); valores.append(activo)
        if password is not None:
            campos.append("password = ?"); valores.append(self.hash_password(password))

        if not campos:
            return False

        valores.append(usuario_id)
        query = f"UPDATE usuarios SET {', '.join(campos)} WHERE id = ?"
        self.execute_query(query, tuple(valores))
        return True

    def eliminar_usuario(self, usuario_id):
        """Elimina un usuario. Retorna False si es el único admin o no existe"""
        usuario = self.obtener_usuario_por_id(usuario_id)
        if not usuario:
            return False
        # No permitir eliminar al único administrador
        if usuario[4] == 'admin':
            admins = self.fetch_all("SELECT id FROM usuarios WHERE rol = 'admin' AND activo = 1")
            if len(admins) <= 1:
                return False
        self.execute_query("DELETE FROM usuarios WHERE id = ?", (usuario_id,))
        return True

    def cambiar_password(self, usuario_id, password):
        """Cambia la contraseña de un usuario"""
        password_hash = self.hash_password(password)
        self.execute_query(
            "UPDATE usuarios SET password = ? WHERE id = ?",
            (password_hash, usuario_id)
        )
        return True

    # ------------------------------------------------------------------ #
    # Backup y restauración de base de datos
    # ------------------------------------------------------------------ #
    def backup_db(self, ruta_destino):
        """Crea una copia de seguridad de la base de datos en la ruta indicada"""
        dest = sqlite3.connect(ruta_destino)
        self.conn.backup(dest)
        dest.close()
        return True

    def restaurar_db(self, ruta_origen):
        """Restaura la base de datos desde un archivo de backup"""
        ruta_actual = obtener_ruta_db()
        self.conn.close()
        shutil.copy2(ruta_origen, ruta_actual)
        self.conn = sqlite3.connect(ruta_actual)
        self.create_tables()
        return True
