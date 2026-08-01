from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = BASE_DIR / "rma.db"
LOG_DIR = BASE_DIR / "logs"
REPORTS_DIR = BASE_DIR / "reports"
BACKUPS_DIR = BASE_DIR / "backups"
ASSETS_DIR = BASE_DIR / "assets"

APP_NAME = "Control de Garantías RMA"
APP_VERSION = "2.0.0"

RMA_STATUSES = [
    "Recibido",
    "En diagnóstico",
    "Enviado a proveedor",
    "Aprobado",
    "En reparación",
    "Listo para entrega",
    "Reemplazado",
    "Entregado",
    "Rechazado",
    "Cerrado",
]

RMA_PRIORITIES = ["Baja", "Media", "Alta", "Urgente"]
ATTACHMENTS_DIR = BASE_DIR / "attachments"
