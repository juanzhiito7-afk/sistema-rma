from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QPlainTextEdit,
    QVBoxLayout,
)


class ClientDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Nuevo cliente")
        self.setMinimumWidth(480)
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.nombre = QLineEdit()
        self.documento = QLineEdit()
        self.telefono = QLineEdit()
        self.correo = QLineEdit()
        self.direccion = QLineEdit()

        form.addRow("Nombre / Razón social *", self.nombre)
        form.addRow("DNI / RUC", self.documento)
        form.addRow("Teléfono", self.telefono)
        form.addRow("Correo", self.correo)
        form.addRow("Dirección", self.direccion)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def data(self):
        return {
            "nombre": self.nombre.text().strip(),
            "documento": self.documento.text().strip(),
            "telefono": self.telefono.text().strip(),
            "correo": self.correo.text().strip(),
            "direccion": self.direccion.text().strip(),
        }


class ProductDialog(QDialog):
    def __init__(self, clients, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Nuevo producto")
        self.setMinimumWidth(480)
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.cliente = QComboBox()
        self.cliente.addItem("Sin cliente asociado", None)
        for row in clients:
            self.cliente.addItem(row["nombre"], row["id"])

        self.tipo = QLineEdit()
        self.marca = QLineEdit()
        self.modelo = QLineEdit()
        self.serie = QLineEdit()
        self.color = QLineEdit()

        form.addRow("Cliente", self.cliente)
        form.addRow("Tipo de producto *", self.tipo)
        form.addRow("Marca", self.marca)
        form.addRow("Modelo", self.modelo)
        form.addRow("Serie / IMEI", self.serie)
        form.addRow("Color", self.color)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def data(self):
        return {
            "client_id": self.cliente.currentData(),
            "tipo": self.tipo.text().strip(),
            "marca": self.marca.text().strip(),
            "modelo": self.modelo.text().strip(),
            "serie": self.serie.text().strip(),
            "color": self.color.text().strip(),
        }


class ProviderDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Nuevo proveedor")
        self.setMinimumWidth(500)
        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.nombre = QLineEdit()
        self.ruc = QLineEdit()
        self.contacto = QLineEdit()
        self.telefono = QLineEdit()
        self.correo = QLineEdit()
        self.direccion = QLineEdit()
        self.observaciones = QPlainTextEdit()
        self.observaciones.setMaximumHeight(90)

        form.addRow("Proveedor *", self.nombre)
        form.addRow("RUC", self.ruc)
        form.addRow("Persona de contacto", self.contacto)
        form.addRow("Teléfono", self.telefono)
        form.addRow("Correo", self.correo)
        form.addRow("Dirección", self.direccion)
        form.addRow("Observaciones", self.observaciones)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def data(self):
        return {
            "nombre": self.nombre.text().strip(),
            "ruc": self.ruc.text().strip(),
            "contacto": self.contacto.text().strip(),
            "telefono": self.telefono.text().strip(),
            "correo": self.correo.text().strip(),
            "direccion": self.direccion.text().strip(),
            "observaciones": self.observaciones.toPlainText().strip(),
        }