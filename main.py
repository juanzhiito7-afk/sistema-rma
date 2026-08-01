import sys
from PySide6.QtWidgets import QApplication

from core.database import initialize_database
from core.logger import configure_logging
from ui.app_window import AppWindow


def main() -> None:
    configure_logging()
    initialize_database()

    app = QApplication(sys.argv)
    app.setApplicationName("Sistema RMA")
    app.setOrganizationName("Servicio Técnico")

    window = AppWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()