from core.database import get_connection


class ProductRepository:
    def create(self, data: dict) -> int:
        with get_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO products (
                    client_id, tipo, marca, modelo, serie, color
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    data.get("client_id"),
                    data["tipo"],
                    data.get("marca", ""),
                    data.get("modelo", ""),
                    data.get("serie", ""),
                    data.get("color", ""),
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
                    p.*,
                    c.nombre AS cliente,
                    COUNT(r.id) AS total_rma
                FROM products p
                LEFT JOIN clients c ON c.id = p.client_id
                LEFT JOIN rma r ON r.serie = p.serie AND p.serie <> ''
                WHERE p.tipo LIKE ?
                   OR p.marca LIKE ?
                   OR p.modelo LIKE ?
                   OR p.serie LIKE ?
                   OR c.nombre LIKE ?
                GROUP BY p.id
                ORDER BY p.id DESC
                """,
                (value, value, value, value, value),
            ).fetchall()