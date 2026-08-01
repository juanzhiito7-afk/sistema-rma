import logging
import sqlite3

from models.rma import RMA
from repositories.rma_repository import RMARepository

logger = logging.getLogger(__name__)


class RMAService:
    def __init__(self) -> None:
        self.repository = RMARepository()

    def generate_code(self) -> str:
        return self.repository.generate_code()

    def create(self, data: dict) -> int:
        required = {
            "cliente": "Ingrese el nombre del cliente.",
            "tipo_equipo": "Seleccione el tipo de equipo.",
            "falla_reportada": "Describa la falla reportada.",
        }

        for field, message in required.items():
            if not str(data.get(field, "")).strip():
                raise ValueError(message)

        if not data.get("codigo") or self.repository.code_exists(data["codigo"]):
            data["codigo"] = self.repository.generate_code()
        rma = RMA(**data)
        try:
            rma_id = self.repository.create(rma)
        except sqlite3.IntegrityError as error:
            if "rma.codigo" not in str(error):
                raise
            data["codigo"] = self.repository.generate_code()
            rma = RMA(**data)
            rma_id = self.repository.create(rma)

        logger.info("RMA creado: %s (ID %s)", rma.codigo, rma_id)
        return rma_id

    def search(self, search_text="", status="", priority=""):
        return self.repository.search(search_text, status, priority)

    def get_by_code(self, code: str):
        return self.repository.get_by_code(code)

    def get_history(self, rma_id: int):
        return self.repository.get_history(rma_id)

    def change_status(
        self,
        rma_id: int,
        new_status: str,
        comment: str = "",
    ) -> None:
        self.repository.change_status(rma_id, new_status, comment)
        logger.info("Estado de RMA %s cambiado a %s", rma_id, new_status)

    def add_media(self, rma_id: int, media_type: str, path: str, original_name: str = "") -> int:
        return self.repository.add_media(rma_id, media_type, path, original_name)

    def list_media(self, rma_id: int):
        return self.repository.list_media(rma_id)

    def delete_media(self, media_id: int) -> None:
        self.repository.delete_media(media_id)

    def annul(self, rma_id: int, comment: str = "Orden anulada") -> None:
        self.repository.annul(rma_id, comment)

    def dashboard_counts(self):
        return self.repository.dashboard_counts()