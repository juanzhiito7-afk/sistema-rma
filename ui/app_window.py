from pathlib import Path
import shutil

from PySide6.QtCore import QDate, QFile, Qt, QUrl
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDateEdit,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QDoubleSpinBox,
    QHBoxLayout,
    QWidget,
    QDialog,
)

from core.settings import (
    ATTACHMENTS_DIR,
    REPORTS_DIR,
    RMA_PRIORITIES,
    RMA_STATUSES,
)
from services.rma_service import RMAService
from services.pdf_service import PDFService
from ui.dialogs import DetailDialog, StatusDialog
from ui.gallery_dialogs import GalleryDialog
from ui.management_dialogs import ClientDialog, ProductDialog, ProviderDialog
from services.management_service import ManagementService
from PySide6.QtGui import QPixmap, QDesktopServices
from PySide6.QtWidgets import QFileDialog, QCheckBox, QFrame


BASE_DIR = Path(__file__).resolve().parent
STYLE_PATH = BASE_DIR / "style.qss"


def load_ui(path: Path) -> QWidget:
    file = QFile(str(path))
    if not file.open(QFile.ReadOnly):
        raise RuntimeError(f"No se pudo abrir la interfaz: {path}")

    loader = QUiLoader()
    widget = loader.load(file)
    file.close()

    if widget is None:
        raise RuntimeError(f"No se pudo cargar la interfaz: {path}")

    return widget


class AppWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.rma_service = RMAService()
        self.pdf_service = PDFService()
        self.pdf_document = None
        self.pdf_view = None
        self.preview_pdf_path = None
        self.management_service = ManagementService()
        self.selected_logo_path = ''
        self.current_rows = []

        loaded_window = load_ui(BASE_DIR / "main_window.ui")
        self.setCentralWidget(loaded_window.centralWidget())
        self.setWindowTitle(loaded_window.windowTitle())
        self.setMinimumSize(loaded_window.minimumSize())
        self.resize(1450, 850)

        self.apply_styles()
        self.load_pages()
        self.configure_navigation()
        self.configure_new_rma()
        self.configure_registry()
        self.configure_management_pages()
        self.load_company_settings()
        self.refresh_all()

    def apply_styles(self) -> None:
        if STYLE_PATH.exists():
            self.setStyleSheet(STYLE_PATH.read_text(encoding="utf-8"))

    def load_pages(self) -> None:
        self.stack = self.findChild(QStackedWidget, "stackedWidget")
        if self.stack is None:
            raise RuntimeError("No se encontró stackedWidget.")

        replacements = {
            0: "dashboard.ui",
            1: "nuevo_rma.ui",
            2: "registro_rma.ui",
            5: "clientes.ui",
            6: "productos.ui",
            7: "proveedores.ui",
            9: "configuracion.ui",
        }

        for index, filename in replacements.items():
            page = load_ui(BASE_DIR / filename)
            old_page = self.stack.widget(index)
            self.stack.removeWidget(old_page)
            old_page.deleteLater()
            self.stack.insertWidget(index, page)

        self.dashboard_page = self.stack.widget(0)
        self.new_rma_page = self.stack.widget(1)
        self.registry_page = self.stack.widget(2)
        self.clients_page = self.stack.widget(5)
        self.products_page = self.stack.widget(6)
        self.providers_page = self.stack.widget(7)
        self.settings_page = self.stack.widget(9)

    def configure_navigation(self) -> None:
        button_pages = {
            "btnDashboard": 0,
            "btnNuevoRMA": 1,
            "btnRegistroRMA": 2,
            "btnBuscarRMA": 2,
            "btnVencidas": 2,
            "btnClientes": 5,
            "btnProductos": 6,
            "btnProveedores": 7,
            "btnReportes": 8,
            "btnConfiguracion": 9,
        }

        self.navigation_buttons = []

        for name, index in button_pages.items():
            button = self.findChild(QPushButton, name)
            if button:
                button.clicked.connect(
                    lambda checked=False, page=index: self.change_page(page)
                )
                self.navigation_buttons.append(button)

        header_new = self.findChild(QPushButton, "btnHeaderNuevo")
        if header_new:
            header_new.clicked.connect(lambda: self.change_page(1))

        quick_map = {
            "btnQuickNuevo": 1,
            "btnQuickRegistro": 2,
            "btnQuickVencidos": 2,
        }
        for name, index in quick_map.items():
            button = self.findChild(QPushButton, name)
            if button:
                button.clicked.connect(
                    lambda checked=False, page=index: self.change_page(page)
                )

        dashboard_refresh = self.findChild(
            QPushButton, "btnDashboardActualizar"
        )
        if dashboard_refresh:
            dashboard_refresh.clicked.connect(self.refresh_dashboard)

        exit_button = self.findChild(QPushButton, "btnSalir")
        if exit_button:
            exit_button.clicked.connect(self.close)

    def change_page(self, index: int) -> None:
        self.stack.setCurrentIndex(index)

        for button in self.navigation_buttons:
            button.setChecked(False)

        mapping = {
            0: "btnDashboard",
            1: "btnNuevoRMA",
            2: "btnRegistroRMA",
            5: "btnClientes",
            6: "btnProductos",
            7: "btnProveedores",
            8: "btnReportes",
            9: "btnConfiguracion",
        }

        selected = self.findChild(QPushButton, mapping.get(index, ""))
        if selected:
            selected.setChecked(True)

        if index == 0:
            self.refresh_dashboard()
        elif index == 2:
            self.refresh_registry()

    def configure_new_rma(self) -> None:
        p = self.new_rma_page

        self.txt_codigo = p.findChild(QLineEdit, "txtCodigoRMA")
        self.date_ingreso = p.findChild(QDateEdit, "dateIngreso")
        self.cmb_prioridad = p.findChild(QComboBox, "cmbPrioridad")
        self.txt_cliente = p.findChild(QLineEdit, "txtCliente")
        self.txt_telefono = p.findChild(QLineEdit, "txtTelefono")
        self.txt_correo = p.findChild(QLineEdit, "txtCorreo")
        self.txt_documento_cliente = p.findChild(
            QLineEdit, "txtDocumentoCliente"
        )
        self.txt_direccion_cliente = p.findChild(
            QLineEdit, "txtDireccionCliente"
        )
        self.cmb_tipo = p.findChild(QComboBox, "cmbTipoEquipo")
        self.txt_marca = p.findChild(QLineEdit, "txtMarca")
        self.txt_modelo = p.findChild(QLineEdit, "txtModelo")
        self.txt_serie = p.findChild(QLineEdit, "txtSerie")
        self.date_compra = p.findChild(QDateEdit, "dateCompra")
        self.txt_comprobante = p.findChild(QLineEdit, "txtComprobante")
        self.txt_lugar = p.findChild(QLineEdit, "txtLugarCompra")
        self.date_vencimiento = p.findChild(QDateEdit, "dateVencimiento")
        self.date_entrega_estimada = p.findChild(
            QDateEdit, "dateEntregaEstimada"
        )
        self.txt_falla = p.findChild(QPlainTextEdit, "txtFalla")
        self.txt_accesorios = p.findChild(QPlainTextEdit, "txtAccesorios")
        self.txt_trabajo = p.findChild(QPlainTextEdit, "txtTrabajo")
        self.txt_patron_pin = None
        self.cmb_estado_fisico = p.findChild(QComboBox, "cmbEstadoFisico")
        self.cmb_tecnico = p.findChild(QComboBox, "cmbTecnico")
        self.cmb_forma_pago = p.findChild(QComboBox, "cmbFormaPago")
        self.spin_cotizacion = p.findChild(QDoubleSpinBox, "spinCotizacion")
        self.spin_adelanto = p.findChild(QDoubleSpinBox, "spinAdelanto")
        self.spin_recargo_porcentaje = p.findChild(
            QDoubleSpinBox,
            "spinRecargoPorcentaje"
        )
        self.txt_recargo_monto = p.findChild(QLineEdit, "txtRecargoMonto")
        self.txt_total_servicio = p.findChild(QLineEdit, "txtTotalServicio")
        self.txt_saldo_pendiente = p.findChild(
            QLineEdit, "txtSaldoPendiente"
        )
        self.lbl_foto_equipo = p.findChild(QLabel, "lblFotoEquipo")
        self.lbl_foto_serie = p.findChild(QLabel, "lblFotoSerie")
        self.lbl_foto_accesorios = p.findChild(QLabel, "lblFotoAccesorios")
        self.pending_media = []
        self.foto_equipo_path = ""
        self.foto_serie_path = ""
        self.foto_accesorios_path = ""

        self.cmb_tipo.addItems([
            "Laptop", "PC de escritorio", "Monitor", "Placa madre",
            "Procesador", "Memoria RAM", "SSD / HDD", "Tarjeta gráfica",
            "Fuente de poder", "Impresora", "Periférico", "Otro",
        ])

        self.cmb_estado_fisico.addItems([
            "Sin daños visibles", "Con rayones", "Con golpes",
            "Accesorios incompletos", "Sello de garantía alterado",
            "Posible humedad", "Otro",
        ])

        self.cmb_tecnico.addItems([
            "Sin asignar", "Administrador", "Técnico 1", "Técnico 2"
        ])

        self.date_ingreso.setDate(QDate.currentDate())
        self.date_compra.setDate(QDate.currentDate())
        self.date_vencimiento.setDate(QDate.currentDate().addDays(15))
        self.date_entrega_estimada.setDate(QDate.currentDate().addDays(2))
        self.txt_codigo.setText(self.rma_service.generate_code())

        p.findChild(QPushButton, "btnGuardarRMA").clicked.connect(
            self.save_rma
        )
        p.findChild(QPushButton, "btnLimpiar").clicked.connect(
            self.clear_form
        )
        self.spin_cotizacion.valueChanged.connect(
            self.calculate_financial_summary
        )
        self.spin_adelanto.valueChanged.connect(
            self.calculate_financial_summary
        )
        self.spin_recargo_porcentaje.valueChanged.connect(
            self.calculate_financial_summary
        )

        p.findChild(QPushButton, "btnFotoEquipo").clicked.connect(
            lambda: self.select_order_photo("equipo")
        )
        p.findChild(QPushButton, "btnFotoSerie").clicked.connect(
            lambda: self.select_order_photo("serie")
        )
        p.findChild(QPushButton, "btnFotoAccesorios").clicked.connect(
            lambda: self.select_order_photo("accesorios")
        )

        self.calculate_financial_summary()


    def _financial_values(self) -> tuple[float, float, float]:
        cotizacion = self.spin_cotizacion.value()
        adelanto = self.spin_adelanto.value()
        porcentaje = self.spin_recargo_porcentaje.value()

        recargo = round(cotizacion * porcentaje / 100, 2)
        total = round(cotizacion + recargo, 2)
        saldo = round(max(total - adelanto, 0), 2)

        return recargo, total, saldo

    def calculate_financial_summary(self) -> None:
        recargo, total, saldo = self._financial_values()
        self.txt_recargo_monto.setText(f"S/ {recargo:,.2f}")
        self.txt_total_servicio.setText(f"S/ {total:,.2f}")
        self.txt_saldo_pendiente.setText(f"S/ {saldo:,.2f}")

    def select_order_photo(self, photo_type: str) -> None:
        paths, _ = QFileDialog.getOpenFileNames(self, "Seleccionar fotografías", "", "Imágenes (*.png *.jpg *.jpeg *.webp)")
        if not paths:
            return
        for path in paths:
            self.pending_media.append({"tipo": photo_type, "source_path": path})
        labels={"equipo":self.lbl_foto_equipo,"serie":self.lbl_foto_serie,"accesorios":self.lbl_foto_accesorios}
        count=sum(1 for item in self.pending_media if item["tipo"]==photo_type)
        labels[photo_type].setText(f"{count} fotografía(s) seleccionada(s)")

    def save_pending_media(self, rma_id: int, rma_code: str) -> None:
        if not self.pending_media:
            return
        destination=ATTACHMENTS_DIR/rma_code; destination.mkdir(parents=True,exist_ok=True)
        for index,item in enumerate(self.pending_media,start=1):
            source=Path(item["source_path"])
            if not source.exists():
                continue
            safe_type=item["tipo"].replace(" ","_")
            target=destination/f"{safe_type}_{index:02d}{source.suffix.lower()}"
            counter=1
            while target.exists():
                target=destination/f"{safe_type}_{index:02d}_{counter}{source.suffix.lower()}"; counter+=1
            shutil.copy2(source,target)
            self.rma_service.add_media(rma_id,item["tipo"],str(target),source.name)


    def configure_registry(self) -> None:
        p = self.registry_page

        self.registry_search = p.findChild(QLineEdit, "txtBuscar")
        self.registry_status = p.findChild(QComboBox, "cmbEstado")
        self.registry_priority = p.findChild(QComboBox, "cmbPrioridad")
        self.registry_table = p.findChild(QTableWidget, "tableRMA")
        self.registry_count = p.findChild(QLabel, "lblRegistros")

        self.registry_status.addItems(RMA_STATUSES)
        self.registry_priority.addItems(RMA_PRIORITIES)

        self.registry_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )
        self.registry_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.registry_table.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.registry_table.horizontalHeader().setStretchLastSection(True)
        self.registry_table.setColumnWidth(10, 410)
        self.registry_table.doubleClicked.connect(self.show_selected_detail)

        p.findChild(QPushButton, "btnActualizar").clicked.connect(
            self.refresh_registry
        )
        p.findChild(QPushButton, "btnVerDetalle").clicked.connect(
            self.show_selected_detail
        )
        p.findChild(QPushButton, "btnCambiarEstado").clicked.connect(
            self.change_selected_status
        )

        self.registry_search.textChanged.connect(self.refresh_registry)
        self.registry_status.currentTextChanged.connect(self.refresh_registry)
        self.registry_priority.currentTextChanged.connect(self.refresh_registry)

    def selected_rma(self):
        row_index = self.registry_table.currentRow()
        if row_index < 0 or row_index >= len(self.current_rows):
            QMessageBox.warning(
                self,
                "Seleccione un registro",
                "Seleccione un RMA de la tabla.",
            )
            return None

        return self.current_rows[row_index]

    def show_selected_detail(self) -> None:
        selected = self.selected_rma()
        if selected is None:
            return

        rma = self.rma_service.get_by_code(selected["codigo"])
        history = self.rma_service.get_history(rma["id"])
        media = self.rma_service.list_media(rma["id"])
        dialog = DetailDialog(rma, history, media=media, gallery_callback=lambda: self.open_gallery(rma), parent=self)
        dialog.exec()

    def open_gallery(self, rma) -> None:
        media = self.rma_service.list_media(rma["id"])
        GalleryDialog(rma, media, on_delete=self.delete_media_item, parent=self).exec()

    def delete_media_item(self, item) -> None:
        path = Path(item["ruta"])
        self.rma_service.delete_media(item["id"])
        try:
            if path.exists(): path.unlink()
        except OSError:
            pass

    def change_selected_status(self) -> None:
        selected = self.selected_rma()
        if selected is None:
            return

        dialog = StatusDialog(selected["estado"], self)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        new_status, comment = dialog.values()

        try:
            self.rma_service.change_status(
                selected["id"],
                new_status,
                comment,
            )
        except Exception as error:
            QMessageBox.critical(
                self,
                "No se pudo cambiar el estado",
                str(error),
            )
            return

        QMessageBox.information(
            self,
            "Estado actualizado",
            f"El RMA ahora está en estado: {new_status}",
        )
        self.refresh_all()

    def save_rma(self) -> None:
        data = {
            "codigo": self.txt_codigo.text().strip(),
            "fecha_ingreso": self.date_ingreso.date().toString("yyyy-MM-dd"),
            "prioridad": self.cmb_prioridad.currentText(),
            "cliente": self.txt_cliente.text().strip(),
            "telefono": self.txt_telefono.text().strip(),
            "correo": self.txt_correo.text().strip(),
            "documento_cliente": self.txt_documento_cliente.text().strip(),
            "direccion_cliente": self.txt_direccion_cliente.text().strip(),
            "tipo_equipo": self.cmb_tipo.currentText().strip(),
            "marca": self.txt_marca.text().strip(),
            "modelo": self.txt_modelo.text().strip(),
            "serie": self.txt_serie.text().strip(),
            "fecha_compra": self.date_compra.date().toString("yyyy-MM-dd"),
            "comprobante": self.txt_comprobante.text().strip(),
            "lugar_compra": self.txt_lugar.text().strip(),
            "fecha_vencimiento": self.date_vencimiento.date().toString(
                "yyyy-MM-dd"
            ),
            "falla_reportada": self.txt_falla.toPlainText().strip(),
            "accesorios": self.txt_accesorios.toPlainText().strip(),
            "estado_fisico": self.cmb_estado_fisico.currentText(),
            "tecnico": self.cmb_tecnico.currentText(),
            "forma_pago": self.cmb_forma_pago.currentText(),
            "trabajo_realizar": self.txt_trabajo.toPlainText().strip(),
            "patron_pin": "",
            "cotizacion": self.spin_cotizacion.value(),
            "adelanto": self.spin_adelanto.value(),
            "recargo_porcentaje": self.spin_recargo_porcentaje.value(),
            "recargo_monto": self._financial_values()[0],
            "total_servicio": self._financial_values()[1],
            "saldo_pendiente": self._financial_values()[2],
            "fecha_entrega_estimada": self.date_entrega_estimada.date().toString(
                "yyyy-MM-dd"
            ),
            "foto_equipo": self.foto_equipo_path,
            "foto_serie": self.foto_serie_path,
            "foto_accesorios": self.foto_accesorios_path,
            "estado": "Recibido",
        }

        try:
            rma_id = self.rma_service.create(data)
            self.save_pending_media(rma_id, data["codigo"])
        except ValueError as error:
            QMessageBox.warning(self, "Dato requerido", str(error))
            return
        except Exception as error:
            QMessageBox.critical(
                self,
                "Error al guardar",
                f"No fue posible guardar el RMA.\n\n{error}",
            )
            return

        QMessageBox.information(
            self,
            "RMA registrado",
            f"{data['codigo']} fue guardado correctamente.",
        )

        self.clear_form()
        self.refresh_all()
        self.change_page(2)

    def clear_form(self) -> None:
        for field in [
            self.txt_cliente, self.txt_telefono, self.txt_correo,
            self.txt_marca, self.txt_modelo, self.txt_serie,
            self.txt_comprobante, self.txt_lugar,
            self.txt_documento_cliente, self.txt_direccion_cliente,
        ]:
            field.clear()

        self.txt_falla.clear()
        self.txt_accesorios.clear()
        self.txt_trabajo.clear()
        self.spin_cotizacion.setValue(0)
        self.spin_adelanto.setValue(0)
        self.spin_recargo_porcentaje.setValue(0)
        self.pending_media = []
        self.foto_equipo_path = ""
        self.foto_serie_path = ""
        self.foto_accesorios_path = ""
        self.lbl_foto_equipo.setText("Sin seleccionar")
        self.lbl_foto_serie.setText("Sin seleccionar")
        self.lbl_foto_accesorios.setText("Sin seleccionar")
        self.cmb_prioridad.setCurrentText("Media")
        self.cmb_tipo.setCurrentIndex(0)
        self.cmb_estado_fisico.setCurrentIndex(0)
        self.cmb_tecnico.setCurrentIndex(0)
        self.date_ingreso.setDate(QDate.currentDate())
        self.date_compra.setDate(QDate.currentDate())
        self.date_vencimiento.setDate(QDate.currentDate().addDays(15))
        self.date_entrega_estimada.setDate(QDate.currentDate().addDays(2))
        self.txt_codigo.setText(self.rma_service.generate_code())

    def refresh_registry(self) -> None:
        self.current_rows = list(self.rma_service.search(
            self.registry_search.text().strip(),
            self.registry_status.currentText(),
            self.registry_priority.currentText(),
        ))
        self.registry_table.setRowCount(len(self.current_rows))
        for i, row in enumerate(self.current_rows):
            values = [
                row["codigo"], row["fecha_ingreso"], row["cliente"],
                row["telefono"], row["marca"], row["modelo"],
                f"S/ {float(row['total_servicio'] or 0):,.2f}",
                f"S/ {float(row['adelanto'] or 0):,.2f}",
                f"S/ {float(row['saldo_pendiente'] or 0):,.2f}",
                row["estado"],
            ]
            for j, value in enumerate(values):
                self.registry_table.setItem(i, j, QTableWidgetItem(str(value or "")))
            actions = QWidget()
            layout = QHBoxLayout(actions)
            layout.setContentsMargins(2, 2, 2, 2)
            layout.setSpacing(4)
            specs = [
                ("Ver", lambda checked=False, code=row["codigo"]: self.open_detail_by_code(code)),
                ("PDF", lambda checked=False, code=row["codigo"]: self.action_pdf(code)),
                ("WA", lambda checked=False, code=row["codigo"]: self.action_whatsapp(code)),
                ("Hist.", lambda checked=False, code=row["codigo"]: self.open_history_by_code(code)),
                ("Factura", lambda checked=False, code=row["codigo"]: self.action_invoice(code)),
                ("Anular", lambda checked=False, rid=row["id"], code=row["codigo"]: self.action_annul(rid, code)),
            ]
            for text, callback in specs:
                button = QPushButton(text)
                button.setProperty("compactAction", True)
                button.clicked.connect(callback)
                layout.addWidget(button)
            self.registry_table.setCellWidget(i, 10, actions)
            self.registry_table.setRowHeight(i, 42)
        self.registry_table.resizeColumnsToContents()
        self.registry_table.setColumnWidth(10, 410)
        self.registry_count.setText(f"Registros: {len(self.current_rows)}")

    def open_detail_by_code(self, code: str) -> None:
        rma = self.rma_service.get_by_code(code)
        if not rma:
            return
        history = self.rma_service.get_history(rma["id"])
        media = self.rma_service.list_media(rma["id"])
        dialog = DetailDialog(rma, history, media=media, gallery_callback=lambda: self.open_gallery(rma), parent=self)
        dialog.exec()

    def open_history_by_code(self, code: str) -> None:
        self.open_detail_by_code(code)

    def action_pdf(self, code: str) -> None:
        rma = self.rma_service.get_by_code(code)
        if not rma:
            QMessageBox.warning(self, "PDF", "No se encontró la orden.")
            return
        try:
            company = self.management_service.settings.get_all()
            media = self.rma_service.list_media(rma["id"])
            path = self.pdf_service.generate(
                rma, company, self.current_pdf_settings(), media
            )
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
        except Exception as error:
            QMessageBox.critical(
                self, "Generación PDF",
                f"No fue posible generar el PDF.\n\n{error}"
            )

    def action_invoice(self, code: str) -> None:
        QMessageBox.information(self, "Factura", f"Módulo de comprobante para {code} preparado para la siguiente etapa.")

    def action_whatsapp(self, code: str) -> None:
        rma = self.rma_service.get_by_code(code)
        phone = ''.join(ch for ch in (rma["telefono"] or "") if ch.isdigit())
        if not phone:
            QMessageBox.warning(self, "WhatsApp", "La orden no tiene un teléfono válido.")
            return
        if len(phone) == 9:
            phone = "51" + phone
        message = f"Hola {rma['cliente']}, su orden {code} está en estado: {rma['estado']}."
        from urllib.parse import quote
        QDesktopServices.openUrl(QUrl(f"https://wa.me/{phone}?text={quote(message)}"))

    def action_annul(self, rma_id: int, code: str) -> None:
        answer = QMessageBox.question(self, "Anular orden", f"¿Deseas anular la orden {code}?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        self.rma_service.annul(rma_id, "Orden anulada desde Órdenes guardadas")
        self.refresh_all()

    def refresh_dashboard(self) -> None:
        counts = self.rma_service.dashboard_counts()

        labels = {
            "lblTotalValor": counts["total"],
            "lblAbiertosValor": counts["abiertos"],
            "lblDiagnosticoValor": counts["diagnostico"],
            "lblEntregaValor": counts["entrega"],
            "lblVencidosValor": counts["vencidos"],
        }

        for name, value in labels.items():
            label = self.dashboard_page.findChild(QLabel, name)
            if label:
                label.setText(str(value))

        latest = self.dashboard_page.findChild(
            QTableWidget, "tableUltimosRMA"
        )
        rows = list(self.rma_service.search())[:8]
        latest.setRowCount(len(rows))

        for row_index, row in enumerate(rows):
            values = [
                row["codigo"], row["fecha_ingreso"], row["cliente"],
                row["tipo_equipo"], row["estado"], row["tecnico"],
            ]

            for column_index, value in enumerate(values):
                latest.setItem(
                    row_index,
                    column_index,
                    QTableWidgetItem(str(value or "")),
                )

        latest.resizeColumnsToContents()

        alerts = self.dashboard_page.findChild(QListWidget, "listAlertas")
        alerts.clear()

        if counts["vencidos"]:
            alerts.addItem(
                f"⚠ {counts['vencidos']} RMA vencido(s)."
            )

        if counts["entrega"]:
            alerts.addItem(
                f"✓ {counts['entrega']} equipo(s) listos para entregar."
            )

        if alerts.count() == 0:
            alerts.addItem("No existen alertas pendientes.")


    def configure_management_pages(self) -> None:
        self.client_search = self.clients_page.findChild(
            QLineEdit, "txtBuscarCliente"
        )
        self.client_table = self.clients_page.findChild(
            QTableWidget, "tableClientes"
        )
        self.clients_page.findChild(
            QPushButton, "btnNuevoCliente"
        ).clicked.connect(self.add_client)
        self.client_search.textChanged.connect(self.refresh_clients)

        self.product_search = self.products_page.findChild(
            QLineEdit, "txtBuscarProducto"
        )
        self.product_table = self.products_page.findChild(
            QTableWidget, "tableProductos"
        )
        self.products_page.findChild(
            QPushButton, "btnNuevoProducto"
        ).clicked.connect(self.add_product)
        self.product_search.textChanged.connect(self.refresh_products)

        self.provider_search = self.providers_page.findChild(
            QLineEdit, "txtBuscarProveedor"
        )
        self.provider_table = self.providers_page.findChild(
            QTableWidget, "tableProveedores"
        )
        self.providers_page.findChild(
            QPushButton, "btnNuevoProveedor"
        ).clicked.connect(self.add_provider)
        self.provider_search.textChanged.connect(self.refresh_providers)

        self.txt_company_name = self.settings_page.findChild(QLineEdit, "txtEmpresaNombre")
        self.txt_company_phone = self.settings_page.findChild(QLineEdit, "txtEmpresaTelefono")
        self.txt_company_whatsapp = self.settings_page.findChild(QLineEdit, "txtEmpresaWhatsapp")
        self.txt_company_address = self.settings_page.findChild(QLineEdit, "txtEmpresaDireccion")
        self.txt_company_email = self.settings_page.findChild(QLineEdit, "txtEmpresaCorreo")
        self.txt_company_schedule = self.settings_page.findChild(QLineEdit, "txtEmpresaHorario")
        self.txt_copy1 = self.settings_page.findChild(QLineEdit, "txtCopia1")
        self.txt_copy2 = self.settings_page.findChild(QLineEdit, "txtCopia2")
        self.logo_preview = self.settings_page.findChild(QLabel, "lblLogoPreview")
        self.settings_page.findChild(QPushButton, "btnSeleccionarLogo").clicked.connect(self.select_logo)
        self.settings_page.findChild(QPushButton, "btnQuitarLogo").clicked.connect(self.remove_logo)
        self.settings_page.findChild(QPushButton, "btnGuardarConfiguracion").clicked.connect(self.save_company_settings)

        self.pdf_designs = self.settings_page.findChild(QListWidget, "listPdfDesigns")
        self.txt_pdf_title = self.settings_page.findChild(QLineEdit, "txtPdfTitulo")
        self.txt_pdf_footer = self.settings_page.findChild(QLineEdit, "txtPdfPie")
        self.chk_pdf_photos = self.settings_page.findChild(QCheckBox, "chkPdfPhotos")
        self.chk_pdf_prices = self.settings_page.findChild(QCheckBox, "chkPdfPrices")
        self.lbl_pdf_active = self.settings_page.findChild(QLabel, "lblPdfActiveDesign")
        self.pdf_preview_host = self.settings_page.findChild(QFrame, "pdfPreviewHost")
        self.settings_page.findChild(QPushButton, "btnActualizarVistaPdf").clicked.connect(self.refresh_pdf_preview)
        self.settings_page.findChild(QPushButton, "btnAbrirVistaPdf").clicked.connect(self.open_preview_pdf)
        self.pdf_designs.currentRowChanged.connect(self.on_pdf_design_changed)
        self.configure_pdf_viewer()


    def configure_pdf_viewer(self) -> None:
        layout = self.pdf_preview_host.layout()
        try:
            from PySide6.QtPdf import QPdfDocument
            from PySide6.QtPdfWidgets import QPdfView
            self.pdf_document = QPdfDocument(self)
            self.pdf_view = QPdfView(self.pdf_preview_host)
            self.pdf_view.setDocument(self.pdf_document)
            self.pdf_view.setPageMode(QPdfView.PageMode.MultiPage)
            self.pdf_view.setZoomMode(QPdfView.ZoomMode.FitToWidth)
            layout.addWidget(self.pdf_view)
        except Exception:
            label = QLabel(
                "Vista previa integrada no disponible. "
                "Pulsa «Abrir PDF de vista previa»."
            )
            label.setWordWrap(True)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(label)

    def current_pdf_settings(self) -> dict:
        design = "01_original" if self.pdf_designs.currentRow() == 0 else "02_clasico"
        settings = self.management_service.settings.get_all()
        return {
            "pdf_design": design,
            "pdf_title": self.txt_pdf_title.text().strip(),
            "pdf_footer": self.txt_pdf_footer.text().strip(),
            "pdf_include_photos": "1" if self.chk_pdf_photos.isChecked() else "0",
            "pdf_show_prices": "1" if self.chk_pdf_prices.isChecked() else "0",
            "garantia_condiciones": settings.get("garantia_condiciones", ""),
        }

    def on_pdf_design_changed(self, row: int) -> None:
        self.lbl_pdf_active.setText(
            "Diseño activo: 01 Original del sistema"
            if row == 0 else
            "Diseño activo: 02 Clásico pulido"
        )

    def preview_rma(self):
        rows = list(self.rma_service.search())
        if rows:
            return rows[0]
        return {
            "codigo": "RMA-2026-00001",
            "fecha_ingreso": QDate.currentDate().toString("yyyy-MM-dd"),
            "cliente": "Cliente de ejemplo",
            "telefono": "999999999",
            "documento_cliente": "00000000",
            "direccion_cliente": "Lima, Perú",
            "correo": "cliente@ejemplo.com",
            "tipo_equipo": "Laptop",
            "marca": "Marca",
            "modelo": "Modelo",
            "serie": "SERIE-001",
            "accesorios": "Cargador y cable",
            "tecnico": "Administrador",
            "estado_fisico": "Sin daños visibles",
            "estado": "Recibido",
            "falla_reportada": "Equipo no enciende.",
            "trabajo_realizar": "Diagnóstico técnico inicial.",
            "adelanto": 50,
            "saldo_pendiente": 100,
            "total_servicio": 150,
        }

    def refresh_pdf_preview(self) -> None:
        try:
            rma = self.preview_rma()
            company = self.management_service.settings.get_all()
            media = []
            try:
                rma_id = rma["id"]
                if rma_id:
                    media = self.rma_service.list_media(rma_id)
            except Exception:
                pass
            self.preview_pdf_path = self.pdf_service.generate_preview(
                rma, company, self.current_pdf_settings(), media
            )
            if self.pdf_document is not None:
                self.pdf_document.load(str(self.preview_pdf_path))
        except Exception as error:
            QMessageBox.critical(
                self, "Vista previa PDF",
                f"No fue posible generar la vista previa.\n\n{error}"
            )

    def open_preview_pdf(self) -> None:
        if not self.preview_pdf_path or not Path(self.preview_pdf_path).exists():
            self.refresh_pdf_preview()
        if self.preview_pdf_path and Path(self.preview_pdf_path).exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.preview_pdf_path)))


    def add_client(self) -> None:
        dialog = ClientDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            self.management_service.create_client(dialog.data())
        except ValueError as error:
            QMessageBox.warning(self, "Dato requerido", str(error))
            return
        self.refresh_clients()

    def add_product(self) -> None:
        clients = self.management_service.clients.list_all()
        dialog = ProductDialog(clients, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            self.management_service.create_product(dialog.data())
        except ValueError as error:
            QMessageBox.warning(self, "Dato requerido", str(error))
            return
        self.refresh_products()

    def add_provider(self) -> None:
        dialog = ProviderDialog(self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            self.management_service.create_provider(dialog.data())
        except ValueError as error:
            QMessageBox.warning(self, "Dato requerido", str(error))
            return
        self.refresh_providers()

    def refresh_clients(self) -> None:
        rows = self.management_service.clients.search(
            self.client_search.text().strip()
        )
        self.client_table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            values = [
                row["id"], row["nombre"], row["documento"],
                row["telefono"], row["correo"], row["total_rma"],
            ]
            for j, value in enumerate(values):
                self.client_table.setItem(
                    i, j, QTableWidgetItem(str(value or ""))
                )
        self.client_table.resizeColumnsToContents()

    def refresh_products(self) -> None:
        rows = self.management_service.products.search(
            self.product_search.text().strip()
        )
        self.product_table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            values = [
                row["id"], row["tipo"], row["marca"], row["modelo"],
                row["serie"], row["cliente"], row["total_rma"],
            ]
            for j, value in enumerate(values):
                self.product_table.setItem(
                    i, j, QTableWidgetItem(str(value or ""))
                )
        self.product_table.resizeColumnsToContents()

    def refresh_providers(self) -> None:
        rows = self.management_service.providers.search(
            self.provider_search.text().strip()
        )
        self.provider_table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            values = [
                row["id"], row["nombre"], row["ruc"], row["contacto"],
                row["telefono"], row["correo"],
            ]
            for j, value in enumerate(values):
                self.provider_table.setItem(
                    i, j, QTableWidgetItem(str(value or ""))
                )
        self.provider_table.resizeColumnsToContents()

    def select_logo(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar logo",
            "",
            "Imágenes (*.png *.jpg *.jpeg *.webp)",
        )
        if not path:
            return
        self.selected_logo_path = path
        self.show_logo_preview(path)

    def remove_logo(self) -> None:
        self.selected_logo_path = ""
        self.logo_preview.clear()
        self.logo_preview.setText("Sin logo")

    def show_logo_preview(self, path: str) -> None:
        pixmap = QPixmap(path)
        if pixmap.isNull():
            self.logo_preview.setText("No se pudo cargar el logo")
            return
        scaled = pixmap.scaled(
            240,
            190,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )
        self.logo_preview.setPixmap(scaled)

    def load_company_settings(self) -> None:
        s = self.management_service.settings.get_all()
        mapping = {
            self.txt_company_name: "empresa_nombre", self.txt_company_phone: "empresa_telefono",
            self.txt_company_whatsapp: "empresa_whatsapp", self.txt_company_address: "empresa_direccion",
            self.txt_company_email: "empresa_correo", self.txt_company_schedule: "empresa_horario",
            self.txt_copy1: "texto_copia_1", self.txt_copy2: "texto_copia_2",
        }
        for widget, key in mapping.items(): widget.setText(s.get(key, ""))
        self.selected_logo_path = s.get("empresa_logo", "")
        if self.selected_logo_path:
            self.show_logo_preview(self.selected_logo_path)
        self.apply_company_settings(s)
        self.pdf_designs.setCurrentRow(
            0 if s.get("pdf_design", "02_clasico") == "01_original" else 1
        )
        self.txt_pdf_title.setText(
            s.get("pdf_title", "CONSTANCIA DE RECEPCIÓN")
        )
        self.txt_pdf_footer.setText(s.get("pdf_footer", ""))
        self.chk_pdf_photos.setChecked(
            s.get("pdf_include_photos", "0") == "1"
        )
        self.chk_pdf_prices.setChecked(
            s.get("pdf_show_prices", "1") == "1"
        )
        self.refresh_pdf_preview()

    def save_company_settings(self) -> None:
        name = self.txt_company_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Dato requerido", "Ingrese el nombre comercial.")
            return
        values = {
            "empresa_nombre": name, "empresa_subtitulo": "SERVICIO TÉCNICO",
            "empresa_logo": self.selected_logo_path,
            "empresa_telefono": self.txt_company_phone.text().strip(),
            "empresa_whatsapp": self.txt_company_whatsapp.text().strip(),
            "empresa_direccion": self.txt_company_address.text().strip(),
            "empresa_correo": self.txt_company_email.text().strip(),
            "empresa_horario": self.txt_company_schedule.text().strip(),
            "texto_copia_1": self.txt_copy1.text().strip(),
            "texto_copia_2": self.txt_copy2.text().strip(),
            **self.current_pdf_settings(),
        }
        self.management_service.settings.save(values)
        self.apply_company_settings(values)
        QMessageBox.information(self, "Configuración", "Configuración guardada correctamente.")

    def apply_company_settings(self, settings: dict) -> None:
        brand = self.findChild(QLabel, "lblBrand")
        brand_sub = self.findChild(QLabel, "lblBrandSub")
        title = self.findChild(QLabel, "lblTitle")

        if brand:
            brand.setText(settings.get("empresa_nombre", "RMA CONTROL"))
        if brand_sub:
            brand_sub.setText(
                settings.get("empresa_subtitulo", "SERVICIO TÉCNICO")
            )
        if title:
            title.setText(
                f"{settings.get('empresa_nombre', 'RMA CONTROL')} - "
                "CONTROL DE GARANTÍAS"
            )


    def refresh_all(self) -> None:
        self.refresh_registry()
        self.refresh_dashboard()
        self.refresh_clients()
        self.refresh_products()
        self.refresh_providers()