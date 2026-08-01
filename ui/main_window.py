from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Control de Garantías RMA")
        self.resize(1450, 850)
        self.setMinimumSize(1100, 700)

        self.setStyleSheet(self.stylesheet())
        self.build_interface()

    def stylesheet(self) -> str:
        return """
            QMainWindow {
                background-color: #071827;
            }

            QWidget {
                color: #ffffff;
                font-family: "Segoe UI";
                font-size: 13px;
            }

            #sidebar {
                background-color: #061321;
                border-right: 1px solid #17405f;
            }

            #header {
                background-color: #0a1d2e;
                border-bottom: 1px solid #17405f;
            }

            #content {
                background-color: #071827;
            }

            QPushButton {
                background-color: transparent;
                border: none;
                border-radius: 7px;
                padding: 12px;
                text-align: left;
                color: #dbefff;
            }

            QPushButton:hover {
                background-color: #12344f;
            }

            QPushButton:checked {
                background-color: #1689df;
                color: white;
                font-weight: bold;
            }

            #brandTitle {
                font-size: 24px;
                font-weight: 700;
            }

            #brandSubtitle,
            #subtitle {
                color: #8fb1ca;
                font-size: 12px;
            }

            #pageTitle {
                font-size: 22px;
                font-weight: 700;
            }

            #card {
                background-color: #0c2336;
                border: 1px solid #174b70;
                border-radius: 12px;
            }

            #metricCard {
                background-color: #0c2336;
                border: 1px solid #174b70;
                border-radius: 10px;
            }

            #metricNumber {
                font-size: 28px;
                font-weight: 700;
            }

            #metricLabel {
                color: #9bc1dc;
                font-size: 12px;
            }
        """

    def build_interface(self) -> None:
        central = QWidget()
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        main_layout.addWidget(self.create_sidebar())
        main_layout.addWidget(self.create_body(), 1)

        self.setCentralWidget(central)

    def create_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(225)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(16, 24, 16, 18)
        layout.setSpacing(8)

        logo = QLabel("🖥  RMA")
        logo.setObjectName("brandTitle")

        subtitle = QLabel("CONTROL DE GARANTÍAS")
        subtitle.setObjectName("brandSubtitle")

        layout.addWidget(logo)
        layout.addWidget(subtitle)
        layout.addSpacing(24)

        options = [
            ("Dashboard", 0),
            ("Nuevo RMA", 1),
            ("Registro de RMA", 2),
            ("Buscar RMA", 3),
            ("Garantías vencidas", 4),
            ("Clientes", 5),
            ("Productos", 6),
            ("Proveedores", 7),
            ("Reportes", 8),
            ("Configuración", 9),
        ]

        self.menu_buttons = []

        for text, index in options:
            button = QPushButton(text)
            button.setCheckable(True)
            button.clicked.connect(
                lambda checked=False, page=index: self.change_page(page)
            )
            layout.addWidget(button)
            self.menu_buttons.append(button)

        self.menu_buttons[0].setChecked(True)
        layout.addStretch()

        user_card = QFrame()
        user_card.setObjectName("card")
        user_layout = QVBoxLayout(user_card)
        user_layout.setContentsMargins(12, 12, 12, 12)

        user_layout.addWidget(QLabel("Usuario"))
        admin = QLabel("Administrador")
        admin.setStyleSheet("color: #4ee685; font-weight: bold;")
        user_layout.addWidget(admin)

        layout.addWidget(user_card)

        return sidebar

    def create_body(self) -> QWidget:
        body = QWidget()
        body.setObjectName("content")

        layout = QVBoxLayout(body)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QFrame()
        header.setObjectName("header")
        header.setFixedHeight(82)

        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(26, 10, 26, 10)

        title_group = QVBoxLayout()

        title = QLabel("CONTROL DE GARANTÍAS RMA")
        title.setObjectName("pageTitle")

        subtitle = QLabel(
            "Sistema profesional de gestión de garantías y servicio técnico"
        )
        subtitle.setObjectName("subtitle")

        title_group.addWidget(title)
        title_group.addWidget(subtitle)

        header_layout.addLayout(title_group)
        header_layout.addStretch()

        exit_button = QPushButton("Salir")
        exit_button.setFixedWidth(90)
        exit_button.clicked.connect(self.close)
        header_layout.addWidget(exit_button)

        self.pages = QStackedWidget()
        self.pages.addWidget(self.create_dashboard_page())

        page_names = [
            "Nuevo ingreso de garantía",
            "Registro de RMA",
            "Buscar RMA",
            "Garantías vencidas",
            "Clientes",
            "Productos",
            "Proveedores",
            "Reportes",
            "Configuración",
        ]

        for name in page_names:
            self.pages.addWidget(self.create_placeholder_page(name))

        layout.addWidget(header)
        layout.addWidget(self.pages, 1)

        return body

    def create_dashboard_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(18)

        title = QLabel("Dashboard")
        title.setObjectName("pageTitle")
        layout.addWidget(title)

        metrics_layout = QHBoxLayout()
        metrics_layout.setSpacing(14)

        metrics = [
            ("Total RMA", "0"),
            ("RMA abiertos", "0"),
            ("En diagnóstico", "0"),
            ("Listos para entrega", "0"),
            ("Vencidos", "0"),
        ]

        for label_text, value_text in metrics:
            card = QFrame()
            card.setObjectName("metricCard")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(18, 15, 18, 15)

            number = QLabel(value_text)
            number.setObjectName("metricNumber")

            label = QLabel(label_text)
            label.setObjectName("metricLabel")

            card_layout.addWidget(number)
            card_layout.addWidget(label)
            metrics_layout.addWidget(card)

        layout.addLayout(metrics_layout)

        welcome = QFrame()
        welcome.setObjectName("card")
        welcome_layout = QVBoxLayout(welcome)
        welcome_layout.setContentsMargins(30, 30, 30, 30)

        welcome_title = QLabel("Sistema RMA iniciado correctamente")
        welcome_title.setObjectName("pageTitle")
        welcome_title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        description = QLabel(
            "En el siguiente paso conectaremos la base de datos SQLite "
            "y construiremos el formulario para registrar garantías."
        )
        description.setObjectName("subtitle")
        description.setWordWrap(True)
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)

        welcome_layout.addStretch()
        welcome_layout.addWidget(welcome_title)
        welcome_layout.addWidget(description)
        welcome_layout.addStretch()

        layout.addWidget(welcome, 1)
        return page

    def create_placeholder_page(self, title: str) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 24, 24, 24)

        card = QFrame()
        card.setObjectName("card")

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(30, 30, 30, 30)

        label = QLabel(title)
        label.setObjectName("pageTitle")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        description = QLabel(
            "Este módulo será desarrollado en los siguientes pasos."
        )
        description.setObjectName("subtitle")
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)

        card_layout.addStretch()
        card_layout.addWidget(label)
        card_layout.addWidget(description)
        card_layout.addStretch()

        layout.addWidget(card)
        return page

    def change_page(self, index: int) -> None:
        self.pages.setCurrentIndex(index)

        for position, button in enumerate(self.menu_buttons):
            button.setChecked(position == index)