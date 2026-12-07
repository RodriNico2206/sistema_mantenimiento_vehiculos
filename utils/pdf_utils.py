# utils/pdf_utils.py
import os
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT


def generar_reporte_vehiculo_pdf(db, vehiculo_id, ruta_salida):
    """
    Genera un reporte PDF de mantenimiento de un vehículo basado en la plantilla
    templates/reporte_mantenimiento.html.
    """
    # Datos del vehículo
    vehiculo = db.fetch_one(
        "SELECT placa, marca, modelo, anio, color, kilometraje_actual FROM vehiculos WHERE id = ?",
        (vehiculo_id,)
    )
    if not vehiculo:
        raise ValueError("Vehículo no encontrado")

    placa, marca, modelo, anio, color, km_actual = vehiculo

    # Servicios del vehículo
    servicios = db.fetch_all(
        """SELECT fecha_servicio, tipo_servicio, descripcion, kilometraje_aplicado,
                  kilometraje_proximo_servicio, costo, taller
           FROM servicios
           WHERE vehiculo_id = ?
           ORDER BY fecha_servicio DESC""",
        (vehiculo_id,)
    )

    fecha_reporte = datetime.now().strftime("%d/%m/%Y %H:%M")

    # Ingreso total
    ingreso_total = sum((s[5] or 0) for s in servicios)

    # Estilos
    styles = getSampleStyleSheet()
    estilo_titulo = ParagraphStyle(
        'Titulo', parent=styles['Title'],
        fontSize=16, textColor=colors.HexColor('#2c3e50'),
        alignment=TA_CENTER, spaceAfter=10
    )
    estilo_subtitulo = ParagraphStyle(
        'Subtitulo', parent=styles['Normal'],
        fontSize=10, textColor=colors.HexColor('#7f8c8d'),
        alignment=TA_CENTER, spaceAfter=20
    )
    estilo_info = ParagraphStyle(
        'Info', parent=styles['Normal'],
        fontSize=10, textColor=colors.HexColor('#2c3e50'), spaceAfter=2
    )
    estilo_total = ParagraphStyle(
        'Total', parent=styles['Normal'],
        fontSize=12, textColor=colors.HexColor('#2c3e50'),
        alignment=TA_LEFT, spaceBefore=10
    )

    doc = SimpleDocTemplate(
        ruta_salida,
        pagesize=A4,
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title=f"Reporte de Mantenimiento - {placa}",
        author="Sistema de Mantenimiento de Vehículos"
    )

    elementos = []

    # Título
    elementos.append(Paragraph("Reporte de Mantenimiento del Vehículo", estilo_titulo))
    elementos.append(Paragraph(fecha_reporte, estilo_subtitulo))

    # Información del vehículo
    datos_info = [
        [Paragraph("<b>Placa:</b>", estilo_info), Paragraph(placa, estilo_info)],
        [Paragraph("<b>Marca:</b>", estilo_info), Paragraph(marca, estilo_info)],
        [Paragraph("<b>Modelo:</b>", estilo_info), Paragraph(modelo, estilo_info)],
        [Paragraph("<b>Año:</b>", estilo_info), Paragraph(str(anio) if anio else "-", estilo_info)],
        [Paragraph("<b>Color:</b>", estilo_info), Paragraph(color, estilo_info)],
        [Paragraph("<b>Kilometraje Actual:</b>", estilo_info), Paragraph(f"{km_actual} km", estilo_info)],
        [Paragraph("<b>Fecha del Reporte:</b>", estilo_info), Paragraph(fecha_reporte, estilo_info)],
    ]
    tabla_info = Table(datos_info, colWidths=[45 * mm, 110 * mm])
    tabla_info.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('LEFTPADDING', (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
        ('TOPPADDING', (0, 0), (-1, -1), 1),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 1),
        ('LINEBELOW', (0, -1), (-1, -1), 0.5, colors.HexColor('#bdc3c7')),
    ]))
    elementos.append(tabla_info)
    elementos.append(Spacer(1, 10))

    # Tabla de servicios
    elementos.append(Paragraph("Servicios Realizados", ParagraphStyle(
        'ServiciosTitulo', parent=styles['Heading2'],
        fontSize=12, textColor=colors.white, backColor=colors.HexColor('#3498db'),
        spaceBefore=5, spaceAfter=5, leftIndent=3
    )))

    data = [["Fecha", "Tipo Servicio", "Descripción", "KM Aplicado", "KM Próximo", "Costo", "Taller"]]
    for s in servicios:
        # s = (fecha, tipo, descripcion, km_aplicado, km_proximo, costo, taller)
        data.append([
            s[0] or "-",
            s[1] or "-",
            (s[2] or "-")[:40],
            str(s[3]) if s[3] is not None else "0",
            str(s[4]) if s[4] is not None else "0",
            f"${(s[5] or 0):.2f}",
            s[6] or "-"
        ])

    tabla_servicios = Table(data, colWidths=[22 * mm, 35 * mm, 55 * mm, 22 * mm, 25 * mm, 22 * mm, 30 * mm])
    tabla_servicios.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('ALIGN', (2, 0), (2, -1), 'LEFT'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#bdc3c7')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f2f2f2')]),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 3),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
    ]))
    elementos.append(tabla_servicios)

    elementos.append(Spacer(1, 12))

    # Ingreso total
    elementos.append(Paragraph(
        f"<b>Ingresos Totales: ${ingreso_total:,.2f}</b>",
        estilo_total
    ))

    if not servicios:
        elementos.append(Spacer(1, 10))
        elementos.append(Paragraph(
            "Este vehículo no tiene servicios registrados.",
            ParagraphStyle('SinServicios', parent=styles['Normal'],
                           textColor=colors.HexColor('#7f8c8d'), alignment=TA_CENTER)
        ))

    elementos.append(Spacer(1, 20))
    elementos.append(Paragraph(
        "Sistema de Mantenimiento de Vehículos - Reporte generado automáticamente",
        ParagraphStyle('Pie', parent=styles['Normal'],
                       fontSize=8, textColor=colors.HexColor('#95a5a6'), alignment=TA_CENTER)
    ))

    doc.build(elementos)
    return True
