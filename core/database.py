import sqlite3

from core.settings import DATABASE_PATH


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _column_exists(
    connection: sqlite3.Connection,
    table: str,
    column: str,
) -> bool:
    rows = connection.execute(f"PRAGMA table_info({table})").fetchall()
    return any(row["name"] == column for row in rows)


def initialize_database() -> None:
    with get_connection() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS rma (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                codigo TEXT UNIQUE NOT NULL,
                fecha_ingreso TEXT NOT NULL,
                prioridad TEXT NOT NULL DEFAULT 'Media',

                cliente TEXT NOT NULL,
                telefono TEXT,
                correo TEXT,

                tipo_equipo TEXT NOT NULL,
                marca TEXT,
                modelo TEXT,
                serie TEXT,

                fecha_compra TEXT,
                comprobante TEXT,
                lugar_compra TEXT,
                fecha_vencimiento TEXT,

                falla_reportada TEXT NOT NULL,
                accesorios TEXT,
                estado_fisico TEXT,
                tecnico TEXT,

                estado TEXT NOT NULL DEFAULT 'Recibido',
                diagnostico TEXT,
                solucion TEXT,
                observaciones TEXT,
                fecha_entrega TEXT,

                creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                actualizado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS rma_media (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rma_id INTEGER NOT NULL,
                tipo TEXT NOT NULL,
                ruta TEXT NOT NULL,
                nombre_original TEXT,
                creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (rma_id) REFERENCES rma(id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_rma_media_rma
            ON rma_media(rma_id);

            CREATE TABLE IF NOT EXISTS rma_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                rma_id INTEGER NOT NULL,
                estado_anterior TEXT,
                estado_nuevo TEXT NOT NULL,
                comentario TEXT,
                usuario TEXT NOT NULL DEFAULT 'Administrador',
                creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (rma_id) REFERENCES rma(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS clients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                documento TEXT,
                telefono TEXT,
                correo TEXT,
                direccion TEXT,
                creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                client_id INTEGER,
                tipo TEXT NOT NULL,
                marca TEXT,
                modelo TEXT,
                serie TEXT,
                color TEXT,
                creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (client_id) REFERENCES clients(id) ON DELETE SET NULL
            );

            
            CREATE TABLE IF NOT EXISTS providers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                ruc TEXT,
                contacto TEXT,
                telefono TEXT,
                correo TEXT,
                direccion TEXT,
                observaciones TEXT,
                creado_en TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

CREATE TABLE IF NOT EXISTS app_settings (
                clave TEXT PRIMARY KEY,
                valor TEXT
            );

            CREATE INDEX IF NOT EXISTS idx_rma_codigo ON rma(codigo);
            CREATE INDEX IF NOT EXISTS idx_rma_cliente ON rma(cliente);
            CREATE INDEX IF NOT EXISTS idx_rma_serie ON rma(serie);
            CREATE INDEX IF NOT EXISTS idx_rma_estado ON rma(estado);
            CREATE INDEX IF NOT EXISTS idx_history_rma ON rma_history(rma_id);
            """
        )

        # Compatibilidad con bases creadas en pasos anteriores.
        additions = {
            "diagnostico": "TEXT",
            "solucion": "TEXT",
            "observaciones": "TEXT",
            "fecha_entrega": "TEXT",
            "actualizado_en": "TEXT DEFAULT CURRENT_TIMESTAMP",
            "direccion_cliente": "TEXT",
            "documento_cliente": "TEXT",
            "forma_pago": "TEXT",
            "trabajo_realizar": "TEXT",
            "patron_pin": "TEXT",
            "cotizacion": "REAL DEFAULT 0",
            "adelanto": "REAL DEFAULT 0",
            "recargo_porcentaje": "REAL DEFAULT 0",
            "recargo_monto": "REAL DEFAULT 0",
            "total_servicio": "REAL DEFAULT 0",
            "saldo_pendiente": "REAL DEFAULT 0",
            "fecha_entrega_estimada": "TEXT",
            "foto_equipo": "TEXT",
            "foto_serie": "TEXT",
            "foto_accesorios": "TEXT",
        }

        for column, definition in additions.items():
            if not _column_exists(connection, "rma", column):
                connection.execute(
                    f"ALTER TABLE rma ADD COLUMN {column} {definition}"
                )

        connection.commit()