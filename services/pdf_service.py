from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
)
from core.settings import REPORTS_DIR


class PDFService:
    def __init__(self) -> None:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def value(row, key, default=""):
        try:
            value = row[key]
        except Exception:
            value = default
        return default if value is None else value

    @staticmethod
    def money(value) -> str:
        try:
            return f"S/ {float(value or 0):,.2f}"
        except Exception:
            return "S/ 0.00"

    def generate(self, rma, company, settings, media=(), output_path=None):
        code = self.value(rma, "codigo", "RMA")
        output = Path(output_path) if output_path else REPORTS_DIR / f"{code}.pdf"
        design = settings.get("pdf_design", "02_clasico")
        if design == "01_original":
            self._original(rma, company, settings, output)
        else:
            self._classic(rma, company, settings, media, output)
        return output

    def generate_preview(self, rma, company, settings, media=()):
        return self.generate(
            rma, company, settings, media,
            REPORTS_DIR / "_vista_previa_rma.pdf"
        )

    def document(self, output):
        return SimpleDocTemplate(
            str(output), pagesize=A4,
            leftMargin=13*mm, rightMargin=13*mm,
            topMargin=12*mm, bottomMargin=12*mm
        )

    def styles(self):
        styles = getSampleStyleSheet()
        styles.add(ParagraphStyle(
            name="RmaSmall", parent=styles["BodyText"],
            fontSize=7.4, leading=9.2, textColor=colors.HexColor("#253746")
        ))
        styles.add(ParagraphStyle(
            name="RmaTiny", parent=styles["BodyText"],
            fontSize=6.5, leading=8, textColor=colors.HexColor("#253746")
        ))
        styles.add(ParagraphStyle(
            name="RmaCenter", parent=styles["BodyText"],
            fontSize=8, leading=10, alignment=TA_CENTER
        ))
        return styles

    def header(self, company, rma, styles):
        logo = ""
        logo_path = company.get("empresa_logo", "")
        if logo_path and Path(logo_path).exists():
            try:
                logo = Image(logo_path, width=25*mm, height=18*mm)
                logo._restrictSize(25*mm, 18*mm)
            except Exception:
                logo = ""
        company_text = Paragraph(
            f"<b>{company.get('empresa_nombre','RMA CONTROL')}</b><br/>"
            f"{company.get('empresa_subtitulo','SERVICIO TÉCNICO')}<br/>"
            f"{company.get('empresa_direccion','')}<br/>"
            f"{company.get('empresa_telefono','')} "
            f"{company.get('empresa_correo','')}",
            styles["RmaSmall"]
        )
        order_text = Paragraph(
            f"<b>{self.value(rma,'codigo')}</b><br/>"
            f"Fecha: {self.value(rma,'fecha_ingreso')}",
            styles["RmaSmall"]
        )
        table = Table([[logo, company_text, order_text]],
                      colWidths=[29*mm, 105*mm, 45*mm])
        table.setStyle(TableStyle([
            ("VALIGN",(0,0),(-1,-1),"TOP"),
            ("ALIGN",(2,0),(2,0),"RIGHT"),
            ("BOTTOMPADDING",(0,0),(-1,-1),4),
        ]))
        return table

    def box(self, title, rows, widths, styles):
        data = [[Paragraph(f"<b>{title}</b>", styles["RmaSmall"])]]
        for row in rows:
            cells = [
                Paragraph(f"<b>{label}</b><br/>{value or ''}", styles["RmaTiny"])
                for label, value in row
            ]
            while len(cells) < len(widths):
                cells.append("")
            data.append(cells)
        table = Table(data, colWidths=widths)
        table.setStyle(TableStyle([
            ("SPAN",(0,0),(len(widths)-1,0)),
            ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e8f7f7")),
            ("BOX",(0,0),(-1,-1),0.5,colors.HexColor("#b9d7d9")),
            ("INNERGRID",(0,1),(-1,-1),0.25,colors.HexColor("#d5e4e6")),
            ("VALIGN",(0,0),(-1,-1),"TOP"),
            ("LEFTPADDING",(0,0),(-1,-1),4),
            ("RIGHTPADDING",(0,0),(-1,-1),4),
            ("TOPPADDING",(0,0),(-1,-1),3),
            ("BOTTOMPADDING",(0,0),(-1,-1),3),
        ]))
        return table

    def _classic(self, rma, company, settings, media, output):
        styles = self.styles()
        story = [self.header(company, rma, styles), Spacer(1, 3*mm)]
        story.append(self.box("DATOS DEL CLIENTE", [
            [
                ("CLIENTE", self.value(rma,"cliente")),
                ("TELÉFONO", self.value(rma,"telefono")),
                ("DOCUMENTO", self.value(rma,"documento_cliente")),
            ],
            [
                ("DIRECCIÓN / CORREO",
                 f"{self.value(rma,'direccion_cliente')} {self.value(rma,'correo')}"),
                ("EQUIPO", self.value(rma,"tipo_equipo")),
                ("MARCA / MODELO",
                 f"{self.value(rma,'marca')} {self.value(rma,'modelo')}"),
            ],
            [
                ("SERIE / IMEI", self.value(rma,"serie")),
                ("ACCESORIOS", self.value(rma,"accesorios")),
                ("TÉCNICO", self.value(rma,"tecnico")),
            ],
        ], [66*mm,55*mm,58*mm], styles))
        story += [Spacer(1,2.5*mm), self.box("RECEPCIÓN Y TRABAJO", [
            [
                ("ESTADO FÍSICO", self.value(rma,"estado_fisico")),
                ("ESTADO", self.value(rma,"estado")),
            ],
            [
                ("FALLA REPORTADA", self.value(rma,"falla_reportada")),
                ("TRABAJO / REPARACIÓN", self.value(rma,"trabajo_realizar")),
            ],
        ], [89.5*mm,89.5*mm], styles)]
        conditions = settings.get("garantia_condiciones","").replace("\n","<br/>")
        story += [Spacer(1,2.5*mm), self.box("GARANTÍA Y CONDICIONES", [
            [("CONDICIONES", conditions)]
        ], [179*mm], styles)]
        story += [Spacer(1,2.5*mm), self.box("ACEPTACIÓN DEL CLIENTE", [
            [("FIRMA", "<br/><br/><br/>Firma del cliente")]
        ], [179*mm], styles)]
        financial = Table([
            ["ADELANTO","SALDO PENDIENTE","TOTAL DEL SERVICIO"],
            [
                self.money(self.value(rma,"adelanto")),
                self.money(self.value(rma,"saldo_pendiente")),
                self.money(self.value(rma,"total_servicio")),
            ]
        ], colWidths=[59.7*mm]*3)
        financial.setStyle(TableStyle([
            ("BACKGROUND",(0,0),(-1,0),colors.HexColor("#e8f7f7")),
            ("BACKGROUND",(2,1),(2,1),colors.HexColor("#087d85")),
            ("TEXTCOLOR",(2,1),(2,1),colors.white),
            ("BOX",(0,0),(-1,-1),0.5,colors.HexColor("#b9d7d9")),
            ("INNERGRID",(0,0),(-1,-1),0.25,colors.HexColor("#d5e4e6")),
            ("ALIGN",(0,0),(-1,-1),"CENTER"),
            ("TOPPADDING",(0,0),(-1,-1),5),
            ("BOTTOMPADDING",(0,0),(-1,-1),5),
        ]))
        story += [Spacer(1,2.5*mm), financial]

        if settings.get("pdf_include_photos","0") == "1" and media:
            imgs = []
            for item in list(media)[:3]:
                p = Path(item["ruta"])
                if p.exists():
                    try:
                        img = Image(str(p), width=53*mm, height=37*mm)
                        img._restrictSize(53*mm,37*mm)
                        imgs.append(img)
                    except Exception:
                        pass
            if imgs:
                story += [Spacer(1,4*mm), Paragraph(
                    "<b>EVIDENCIAS FOTOGRÁFICAS</b>", styles["RmaSmall"]
                ), Table([imgs], colWidths=[59.7*mm]*len(imgs))]

        story += [Spacer(1,4*mm), Paragraph(
            settings.get("pdf_footer",""), styles["RmaCenter"]
        )]
        self.document(output).build(story)

    def _original(self, rma, company, settings, output):
        styles = self.styles()
        story = [self.header(company, rma, styles), Spacer(1,3*mm)]
        rows = [
            ("CLIENTE",self.value(rma,"cliente"),"TELÉFONO",self.value(rma,"telefono")),
            ("DOCUMENTO",self.value(rma,"documento_cliente"),"CORREO",self.value(rma,"correo")),
            ("EQUIPO",self.value(rma,"tipo_equipo"),"MARCA/MODELO",
             f"{self.value(rma,'marca')} {self.value(rma,'modelo')}"),
            ("SERIE",self.value(rma,"serie"),"ESTADO",self.value(rma,"estado")),
            ("FALLA",self.value(rma,"falla_reportada"),"TRABAJO",self.value(rma,"trabajo_realizar")),
            ("ACCESORIOS",self.value(rma,"accesorios"),"ESTADO FÍSICO",self.value(rma,"estado_fisico")),
        ]
        data = [[
            Paragraph(f"<b>{a}</b>",styles["RmaTiny"]),
            Paragraph(str(b or ""),styles["RmaTiny"]),
            Paragraph(f"<b>{c}</b>",styles["RmaTiny"]),
            Paragraph(str(d or ""),styles["RmaTiny"])
        ] for a,b,c,d in rows]
        table = Table(data,colWidths=[25*mm,65*mm,27*mm,62*mm])
        table.setStyle(TableStyle([
            ("BOX",(0,0),(-1,-1),0.6,colors.HexColor("#5c7380")),
            ("INNERGRID",(0,0),(-1,-1),0.25,colors.HexColor("#9eb0b8")),
            ("BACKGROUND",(0,0),(0,-1),colors.HexColor("#e8f7f7")),
            ("BACKGROUND",(2,0),(2,-1),colors.HexColor("#e8f7f7")),
            ("VALIGN",(0,0),(-1,-1),"TOP"),
            ("TOPPADDING",(0,0),(-1,-1),5),
            ("BOTTOMPADDING",(0,0),(-1,-1),5),
        ]))
        story += [table,Spacer(1,5*mm),Paragraph(
            "<b>CONDICIONES DE GARANTÍA</b><br/>"+
            settings.get("garantia_condiciones","").replace("\n","<br/>"),
            styles["RmaSmall"]
        ),Spacer(1,18*mm),Paragraph(
            "Firma del cliente ______________________________",
            styles["RmaCenter"]
        ),Spacer(1,5*mm),Paragraph(
            f"<b>Total:</b> {self.money(self.value(rma,'total_servicio'))} "
            f"&nbsp;&nbsp; <b>Adelanto:</b> {self.money(self.value(rma,'adelanto'))} "
            f"&nbsp;&nbsp; <b>Saldo:</b> {self.money(self.value(rma,'saldo_pendiente'))}",
            styles["RmaCenter"]
        )]
        self.document(output).build(story)