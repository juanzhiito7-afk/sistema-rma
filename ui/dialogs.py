from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from core.settings import RMA_STATUSES


class StatusDialog(QDialog):
    def __init__(self, current_status: str, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Cambiar estado del RMA")
        self.setMinimumWidth(430)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.status_combo = QComboBox()
        self.status_combo.addItems(RMA_STATUSES)
        self.status_combo.setCurrentText(current_status)

        self.comment_edit = QPlainTextEdit()
        self.comment_edit.setPlaceholderText(
            "Comentario opcional sobre el cambio..."
        )
        self.comment_edit.setMaximumHeight(100)

        form.addRow("Nuevo estado:", self.status_combo)
        form.addRow("Comentario:", self.comment_edit)
        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self) -> tuple[str, str]:
        return (
            self.status_combo.currentText(),
            self.comment_edit.toPlainText().strip(),
        )


class DetailDialog(QDialog):
    def __init__(self, rma, history, media=None, gallery_callback=None, parent=None) -> None:
        super().__init__(parent)
        self.media = list(media or [])
        self.gallery_callback = gallery_callback
        self.setWindowTitle(f"Detalle {rma['codigo']}")
        self.resize(750, 650)

        layout = QVBoxLayout(self)

        details = QTextEdit()
        details.setReadOnly(True)

        html = f"""
        <h2>{rma['codigo']}</h2>
        <p><b>Estado:</b> {rma['estado']} &nbsp;&nbsp;
           <b>Prioridad:</b> {rma['prioridad']}</p>
        <hr>
        <h3>Cliente</h3>
        <p><b>Nombre:</b> {rma['cliente']}<br>
           <b>Teléfono:</b> {rma['telefono'] or ''}<br>
           <b>Correo:</b> {rma['correo'] or ''}</p>
        <h3>Producto</h3>
        <p><b>Equipo:</b> {rma['tipo_equipo']}<br>
           <b>Marca:</b> {rma['marca'] or ''}<br>
           <b>Modelo:</b> {rma['modelo'] or ''}<br>
           <b>Serie:</b> {rma['serie'] or ''}</p>
        <h3>Garantía</h3>
        <p><b>Ingreso:</b> {rma['fecha_ingreso']}<br>
           <b>Compra:</b> {rma['fecha_compra'] or ''}<br>
           <b>Vencimiento:</b> {rma['fecha_vencimiento'] or ''}<br>
           <b>Comprobante:</b> {rma['comprobante'] or ''}</p>
        <h3>Resumen financiero</h3>
        <p><b>Forma de pago:</b> {rma['forma_pago'] or ''}<br>
           <b>Cotización:</b> S/ {float(rma['cotizacion'] or 0):,.2f}<br>
           <b>Adelanto:</b> S/ {float(rma['adelanto'] or 0):,.2f}<br>
           <b>Recargo:</b> S/ {float(rma['recargo_monto'] or 0):,.2f}<br>
           <b>Total:</b> S/ {float(rma['total_servicio'] or 0):,.2f}<br>
           <b>Saldo:</b> S/ {float(rma['saldo_pendiente'] or 0):,.2f}</p>
        <h3>Detalle técnico</h3>
        <p><b>Falla reportada:</b><br>{rma['falla_reportada'] or ''}</p>
        <p><b>Trabajo / reparación:</b><br>{rma['trabajo_realizar'] or ''}</p>
        <p><b>Patrón / PIN:</b> {rma['patron_pin'] or ''}</p>
        <p><b>Accesorios:</b><br>{rma['accesorios'] or ''}</p>
        <p><b>Estado físico:</b> {rma['estado_fisico'] or ''}</p>
        <p><b>Técnico:</b> {rma['tecnico'] or ''}</p>
        """

        details.setHtml(html)
        layout.addWidget(details)

        layout.addWidget(QLabel("Historial de estados"))

        history_box = QTextEdit()
        history_box.setReadOnly(True)

        history_lines = []
        for item in history:
            previous = item["estado_anterior"] or "Creación"
            history_lines.append(
                f"{item['creado_en']} | {previous} → "
                f"{item['estado_nuevo']} | {item['comentario'] or ''}"
            )

        history_box.setPlainText(
            "\n".join(history_lines) or "Sin historial."
        )
        history_box.setMaximumHeight(180)
        layout.addWidget(history_box)

        if self.gallery_callback is not None:
            gallery_button = QPushButton(f"Ver fotografías ({len(self.media)})")
            gallery_button.clicked.connect(self.gallery_callback)
            layout.addWidget(gallery_button)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.clicked.connect(self.accept)
        layout.addWidget(buttons)