from core.database import get_connection


class SettingsRepository:
    DEFAULTS = {
        "empresa_nombre": "RMA CONTROL",
        "empresa_subtitulo": "SERVICIO TÉCNICO",
        "empresa_logo": "",
        "empresa_telefono": "",
        "empresa_whatsapp": "",
        "empresa_direccion": "",
        "empresa_correo": "",
        "empresa_horario": "Lunes a viernes de 9 a 18 h",
        "texto_copia_1": "COPIA CLIENTE",
        "texto_copia_2": "COPIA TALLER",
        "pais": "Perú",
        "idioma": "Español",
        "moneda": "S/ - Sol peruano",
        "dias_garantia": "15",
        "condiciones_garantia": "",
        "pdf_titulo": "ORDEN DE SERVICIO",
        "pdf_pie": "Gracias por su preferencia",
        "ticket_ancho": "80 mm",
        "etiqueta_tamano": "40 x 30 mm",
        "impresora_principal": "",
        "backup_auto": "1",
        "confirmar_anular": "1",
        "whatsapp_default": "",
        "red_local": "0",
        "tema": "Oscuro",
    }

    def get_all(self) -> dict[str, str]:
        values = dict(self.DEFAULTS)
        with get_connection() as connection:
            rows = connection.execute(
                "SELECT clave, valor FROM app_settings"
            ).fetchall()

        for row in rows:
            values[row["clave"]] = row["valor"] or ""

        return values

    def save(self, values: dict[str, str]) -> None:
        with get_connection() as connection:
            for key, value in values.items():
                connection.execute(
                    """
                    INSERT INTO app_settings (clave, valor)
                    VALUES (?, ?)
                    ON CONFLICT(clave)
                    DO UPDATE SET valor = excluded.valor
                    """,
                    (key, value),
                )
            connection.commit()