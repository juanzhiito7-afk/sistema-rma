import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any


DATABASE_PATH = Path(__file__).resolve().parent.parent / "rma.db"


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database() -> None:
    with get_connection() as connection:
        connection.execute(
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
            )
            """
        )
        connection.commit()


def generate_rma_code() -> str:
    year = datetime.now().year

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT codigo
            FROM rma
            WHERE codigo LIKE ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (f"RMA-{year}-%",),
        ).fetchone()

    if row is None:
        next_number = 1
    else:
        try:
            next_number = int(row["codigo"].split("-")[-1]) + 1
        except (ValueError, IndexError):
            next_number = 1

    return f"RMA-{year}-{next_number:05d}"


def insert_rma(data: dict[str, Any]) -> int:
    fields = [
        "codigo",
        "fecha_ingreso",
        "prioridad",
        "cliente",
        "telefono",
        "correo",
        "tipo_equipo",
        "marca",
        "modelo",
        "serie",
        "fecha_compra",
        "comprobante",
        "lugar_compra",
        "fecha_vencimiento",
        "falla_reportada",
        "accesorios",
        "estado_fisico",
        "tecnico",
        "estado",
    ]

    placeholders = ", ".join("?" for _ in fields)
    columns = ", ".join(fields)
    values = [data.get(field, "") for field in fields]

    with get_connection() as connection:
        cursor = connection.execute(
            f"INSERT INTO rma ({columns}) VALUES ({placeholders})",
            values,
        )
        connection.commit()
        return int(cursor.lastrowid)


def list_rma(
    search_text: str = "",
    status: str = "",
    priority: str = "",
) -> list[sqlite3.Row]:
    conditions: list[str] = []
    parameters: list[Any] = []

    if search_text:
        conditions.append(
            """
            (
                codigo LIKE ?
                OR cliente LIKE ?
                OR serie LIKE ?
                OR marca LIKE ?
                OR modelo LIKE ?
                OR tipo_equipo LIKE ?
            )
            """
        )
        value = f"%{search_text}%"
        parameters.extend([value, value, value, value, value, value])

    if status and status != "Todos los estados":
        conditions.append("estado = ?")
        parameters.append(status)

    if priority and priority != "Todas las prioridades":
        conditions.append("prioridad = ?")
        parameters.append(priority)

    where_clause = ""
    if conditions:
        where_clause = "WHERE " + " AND ".join(conditions)

    with get_connection() as connection:
        rows = connection.execute(
            f"""
            SELECT *
            FROM rma
            {where_clause}
            ORDER BY id DESC
            """,
            parameters,
        ).fetchall()

    return rows


def dashboard_counts() -> dict[str, int]:
    with get_connection() as connection:
        total = connection.execute(
            "SELECT COUNT(*) AS value FROM rma"
        ).fetchone()["value"]

        abiertos = connection.execute(
            """
            SELECT COUNT(*) AS value
            FROM rma
            WHERE estado NOT IN ('Entregado', 'Cerrado', 'Rechazado')
            """
        ).fetchone()["value"]

        diagnostico = connection.execute(
            """
            SELECT COUNT(*) AS value
            FROM rma
            WHERE estado = 'En diagnóstico'
            """
        ).fetchone()["value"]

        entrega = connection.execute(
            """
            SELECT COUNT(*) AS value
            FROM rma
            WHERE estado = 'Listo para entrega'
            """
        ).fetchone()["value"]

        vencidos = connection.execute(
            """
            SELECT COUNT(*) AS value
            FROM rma
            WHERE fecha_vencimiento IS NOT NULL
              AND fecha_vencimiento <> ''
              AND date(fecha_vencimiento) < date('now')
              AND estado NOT IN ('Entregado', 'Cerrado', 'Rechazado')
            """
        ).fetchone()["value"]

    return {
        "total": int(total),
        "abiertos": int(abiertos),
        "diagnostico": int(diagnostico),
        "entrega": int(entrega),
        "vencidos": int(vencidos),
    }