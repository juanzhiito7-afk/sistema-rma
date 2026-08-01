from pathlib import Path
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtWidgets import QDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QMessageBox, QPushButton, QScrollArea, QVBoxLayout, QWidget

class ImageViewerDialog(QDialog):
    def __init__(self, image_path: str, parent=None) -> None:
        super().__init__(parent)
        self.image_path=image_path
        self.setWindowTitle(Path(image_path).name)
        self.resize(1000,720)
        layout=QVBoxLayout(self)
        self.image_label=QLabel(); self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        scroll=QScrollArea(); scroll.setWidgetResizable(True); scroll.setWidget(self.image_label); layout.addWidget(scroll)
        row=QHBoxLayout(); row.addStretch()
        btn=QPushButton('Abrir archivo'); btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(self.image_path))); row.addWidget(btn)
        close=QPushButton('Cerrar'); close.clicked.connect(self.accept); row.addWidget(close); layout.addLayout(row)
        pix=QPixmap(self.image_path)
        self.image_label.setPixmap(pix) if not pix.isNull() else self.image_label.setText('No se pudo cargar la imagen.')

class GalleryDialog(QDialog):
    def __init__(self, rma, media, on_delete=None, parent=None) -> None:
        super().__init__(parent)
        self.rma=rma; self.media=list(media); self.on_delete=on_delete
        self.setWindowTitle(f"Fotografías - {rma['codigo']}"); self.resize(1050,720)
        layout=QVBoxLayout(self)
        title=QLabel(f"Galería de evidencias — {rma['codigo']}"); title.setStyleSheet('font-size:20px;font-weight:700;'); layout.addWidget(title)
        layout.addWidget(QLabel(f"{rma['cliente']} · {rma['tipo_equipo']} · {rma['marca'] or ''} {rma['modelo'] or ''}"))
        scroll=QScrollArea(); scroll.setWidgetResizable(True); content=QWidget(); self.grid=QGridLayout(content); self.grid.setSpacing(14); scroll.setWidget(content); layout.addWidget(scroll)
        bottom=QHBoxLayout(); folder=QPushButton('Abrir carpeta del RMA'); folder.clicked.connect(self.open_rma_folder); bottom.addWidget(folder); bottom.addStretch(); close=QPushButton('Cerrar'); close.clicked.connect(self.accept); bottom.addWidget(close); layout.addLayout(bottom)
        self.build_gallery()
    def build_gallery(self):
        while self.grid.count():
            item=self.grid.takeAt(0); w=item.widget(); w.deleteLater() if w else None
        if not self.media:
            lab=QLabel('Este RMA todavía no tiene fotografías.'); lab.setAlignment(Qt.AlignmentFlag.AlignCenter); self.grid.addWidget(lab,0,0); return
        for idx,item in enumerate(self.media):
            card=QFrame(); card.setObjectName('galleryCard'); box=QVBoxLayout(card)
            pic=QLabel(); pic.setMinimumSize(230,150); pic.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pix=QPixmap(item['ruta'])
            pic.setPixmap(pix.scaled(230,150,Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation)) if not pix.isNull() else pic.setText('Archivo no disponible')
            box.addWidget(pic); typ=QLabel(item['tipo'].replace('_',' ').title()); typ.setStyleSheet('font-weight:700;'); box.addWidget(typ)
            name=QLabel(item['nombre_original'] or Path(item['ruta']).name); name.setWordWrap(True); box.addWidget(name)
            row=QHBoxLayout(); view=QPushButton('Ver'); view.clicked.connect(lambda checked=False,p=item['ruta']: self.open_viewer(p)); row.addWidget(view)
            if self.on_delete:
                delete=QPushButton('Eliminar'); delete.clicked.connect(lambda checked=False,m=item:self.delete_item(m)); row.addWidget(delete)
            box.addLayout(row); self.grid.addWidget(card,idx//3,idx%3)
    def open_viewer(self,path):
        if not Path(path).exists(): QMessageBox.warning(self,'Archivo no encontrado','La fotografía ya no existe.'); return
        ImageViewerDialog(path,self).exec()
    def delete_item(self,item):
        if QMessageBox.question(self,'Eliminar fotografía','¿Deseas eliminar esta fotografía?') != QMessageBox.StandardButton.Yes: return
        self.on_delete(item); self.media=[m for m in self.media if m['id']!=item['id']]; self.build_gallery()
    def open_rma_folder(self):
        if self.media: QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(self.media[0]['ruta']).parent)))
