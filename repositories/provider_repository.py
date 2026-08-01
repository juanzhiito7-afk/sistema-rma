from core.database import get_connection


class ProviderRepository:
    def create(self, data: dict) -> int:
        with get_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO providers (
                    nombre, ruc, contacto, telefono,
                    correo, direccion, observaciones
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data["nombre"],
                    data.get("ruc", ""),
                    data.get("contacto", ""),
                    data.get("telefono", ""),
                    data.get("correo", ""),
                    data.get("direccion", ""),
                    data.get("observaciones", ""),
                ),
            )
            connection.commit()
            return int(cursor.lastrowid)

    def search(self, text: str = ""):
        value = f"%{text}%"
        with get_connection() as connection:
            return connection.execute(
                """
                SELECT *
                FROM providers
                WHERE nombre LIKE ?
                   OR ruc LIKE ?
                   OR contacto LIKE ?
                   OR telefono LIKE ?
                   OR correo LIKE ?
                ORDER BY nombre
                """,
                (value, value, value, value, value),
            ).fetchall()