from dataclasses import dataclass
from typing import Optional


@dataclass(slots=True)
class RMA:
    codigo: str
    fecha_ingreso: str
    prioridad: str
    cliente: str
    telefono: str
    correo: str
    tipo_equipo: str
    marca: str
    modelo: str
    serie: str
    fecha_compra: str
    comprobante: str
    lugar_compra: str
    fecha_vencimiento: str
    falla_reportada: str
    accesorios: str
    estado_fisico: str
    tecnico: str

    documento_cliente: str = ""
    direccion_cliente: str = ""
    forma_pago: str = "Efectivo"
    trabajo_realizar: str = ""
    patron_pin: str = ""
    cotizacion: float = 0.0
    adelanto: float = 0.0
    recargo_porcentaje: float = 0.0
    recargo_monto: float = 0.0
    total_servicio: float = 0.0
    saldo_pendiente: float = 0.0
    fecha_entrega_estimada: str = ""
    foto_equipo: str = ""
    foto_serie: str = ""
    foto_accesorios: str = ""

    estado: str = "Recibido"
    id: Optional[int] = None