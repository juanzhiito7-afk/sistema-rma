from core.database import get_connection


class ClientRepository:
    def create(self, data: dict) -> int:
        with get_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO clients (
                    nombre, documento, telefono, correo, direccion
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    data["nombre"],
                    data.get("documento", ""),
                    data.get("telefono", ""),
                    data.get("correo", ""),
                    data.get("direccion", ""),
                ),
            )
            connection.commit()
            return int(cursor.lastrowid)

    def search(self, text: str = ""):
        value = f"%{text}%"
        with get_connection() as connection:
            return connection.execute(
                """
                SELECT
                    c.*,
                    COUNT(r.id) AS total_rma
                FROM clients c
                LEFT JOIN rma r
                    ON LOWER(r.cliente) = LOWER(c.nombre)
                WHERE c.nombre LIKE ?
                   OR c.documento LIKE ?
                   OR c.telefono LIKE ?
                   OR c.correo LIKE ?
                GROUP BY c.id
                ORDER BY c.nombre
                """,
                (value, value, value, value),
            ).fetchall()

    def list_all(self):
        with get_connection() as connection:
            return connection.execute(
                "SELECT * FROM clients ORDER BY nombre"
            ).fetchall()