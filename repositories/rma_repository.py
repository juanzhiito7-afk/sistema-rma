from datetime import datetime
from typing import Any

from core.database import get_connection
from models.rma import RMA


class RMARepository:
    def generate_code(self) -> str:
        year = datetime.now().year
        prefix = f"RMA-{year}-"
        with get_connection() as connection:
            rows = connection.execute(
                "SELECT codigo FROM rma WHERE codigo LIKE ?",
                (f"{prefix}%",),
            ).fetchall()
        highest = 0
        for row in rows:
            try:
                highest = max(highest, int((row["codigo"] or "").rsplit("-", 1)[-1]))
            except (ValueError, IndexError):
                pass
        return f"{prefix}{highest + 1:05d}"

    def code_exists(self, code: str) -> bool:
        with get_connection() as connection:
            return connection.execute(
                "SELECT 1 FROM rma WHERE codigo = ? LIMIT 1", (code,)
            ).fetchone() is not None

    def create(self, rma: RMA) -> int:
        fields = [
            "codigo", "fecha_ingreso", "prioridad", "cliente",
            "telefono", "correo", "tipo_equipo", "marca", "modelo",
            "serie", "fecha_compra", "comprobante", "lugar_compra",
            "fecha_vencimiento", "falla_reportada", "accesorios",
            "estado_fisico", "tecnico",

            "documento_cliente", "direccion_cliente", "forma_pago",
            "trabajo_realizar", "patron_pin",
            "cotizacion", "adelanto", "recargo_porcentaje",
            "recargo_monto", "total_servicio", "saldo_pendiente",
            "fecha_entrega_estimada",
            "foto_equipo", "foto_serie", "foto_accesorios",

            "estado",
        ]

        values = [getattr(rma, field) for field in fields]
        placeholders = ", ".join("?" for _ in fields)
        columns = ", ".join(fields)

        with get_connection() as connection:
            cursor = connection.execute(
                f"INSERT INTO rma ({columns}) VALUES ({placeholders})",
                values,
            )
            rma_id = int(cursor.lastrowid)

            connection.execute(
                """
                INSERT INTO rma_history (
                    rma_id, estado_anterior, estado_nuevo, comentario
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    rma_id,
                    None,
                    rma.estado,
                    "RMA registrado en el sistema",
                ),
            )

            connection.commit()
            return rma_id

    def search(
        self,
        search_text: str = "",
        status: str = "",
        priority: str = "",
    ):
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
            parameters.extend([value] * 6)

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
            return connection.execute(
                f"""
                SELECT *
                FROM rma
                {where_clause}
                ORDER BY id DESC
                """,
                parameters,
            ).fetchall()

    def get_by_code(self, code: str):
        with get_connection() as connection:
            return connection.execute(
                "SELECT * FROM rma WHERE codigo = ?",
                (code,),
            ).fetchone()

    def get_history(self, rma_id: int):
        with get_connection() as connection:
            return connection.execute(
                """
                SELECT *
                FROM rma_history
                WHERE rma_id = ?
                ORDER BY id DESC
                """,
                (rma_id,),
            ).fetchall()

    def change_status(
        self,
        rma_id: int,
        new_status: str,
        comment: str = "",
    ) -> None:
        with get_connection() as connection:
            current = connection.execute(
                "SELECT estado FROM rma WHERE id = ?",
                (rma_id,),
            ).fetchone()

            if current is None:
                raise ValueError("El RMA seleccionado no existe.")

            previous_status = current["estado"]

            fecha_entrega_sql = ""
            parameters: list[Any] = [new_status]

            if new_status in ("Entregado", "Cerrado"):
                fecha_entrega_sql = ", fecha_entrega = date('now')"

            parameters.append(rma_id)

            connection.execute(
                f"""
                UPDATE rma
                SET estado = ?,
                    actualizado_en = CURRENT_TIMESTAMP
                    {fecha_entrega_sql}
                WHERE id = ?
                """,
                parameters,
            )

            connection.execute(
                """
                INSERT INTO rma_history (
                    rma_id,
                    estado_anterior,
                    estado_nuevo,
                    comentario
                )
                VALUES (?, ?, ?, ?)
                """,
                (rma_id, previous_status, new_status, comment),
            )

            connection.commit()

    def add_media(self, rma_id: int, media_type: str, path: str, original_name: str = "") -> int:
        with get_connection() as connection:
            cursor = connection.execute(
                """INSERT INTO rma_media (rma_id, tipo, ruta, nombre_original) VALUES (?, ?, ?, ?)""",
                (rma_id, media_type, path, original_name),
            )
            connection.commit()
            return int(cursor.lastrowid)

    def list_media(self, rma_id: int):
        with get_connection() as connection:
            return connection.execute(
                "SELECT * FROM rma_media WHERE rma_id = ? ORDER BY id",
                (rma_id,),
            ).fetchall()

    def delete_media(self, media_id: int) -> None:
        with get_connection() as connection:
            connection.execute("DELETE FROM rma_media WHERE id = ?", (media_id,))
            connection.commit()

    def annul(self, rma_id: int, comment: str = "Orden anulada") -> None:
        self.change_status(rma_id, "Rechazado", comment)

    def dashboard_counts(self) -> dict[str, int]:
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