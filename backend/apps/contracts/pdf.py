import base64
import io
from html import escape

from PIL import Image as PILImage, ImageOps
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak, KeepTogether

from apps.company.models import CompanyProfile

NAVY = colors.HexColor("#020A2E")
BLUE = colors.HexColor("#2146FF")
GREEN = colors.HexColor("#00E82A")
TEXT = colors.HexColor("#111827")
MUTED = colors.HexColor("#64748B")
LINE = colors.HexColor("#DCE4F2")
SOFT = colors.HexColor("#F5F8FF")
SUCCESS_BG = colors.HexColor("#EAF9F0")
SUCCESS_TEXT = colors.HexColor("#087B43")
WARNING_BG = colors.HexColor("#FFF6E1")
WARNING_TEXT = colors.HexColor("#966000")


def _p(value):
    return escape(str(value or "-"))


def _money(value):
    return f"${value:,.2f}"


def _signature_image(data):
    if not data or "," not in data:
        return None
    try:
        raw = base64.b64decode(data.split(",", 1)[1])
        return Image(io.BytesIO(raw), width=2.1 * inch, height=0.8 * inch)
    except Exception:
        return None


def _private_image(file_field, *, max_width=3.05 * inch, max_height=2.15 * inch):
    """Convierte una imagen privada en un Flowable sin exponer una URL pública."""
    if not file_field:
        return None
    try:
        with file_field.open("rb") as handle:
            raw = handle.read()
        pil = PILImage.open(io.BytesIO(raw))
        pil = ImageOps.exif_transpose(pil).convert("RGB")
        pil.thumbnail((1500, 1500), PILImage.Resampling.LANCZOS)
        out = io.BytesIO()
        pil.save(out, format="JPEG", quality=86, optimize=True)
        out.seek(0)
        width, height = pil.size
        scale = min(max_width / width, max_height / height)
        rendered = Image(out, width=width * scale, height=height * scale)
        rendered._source_buffer = out
        return rendered
    except Exception:
        return None


def _image_box(file_field, caption, small_style, *, max_width=3.05 * inch, max_height=2.15 * inch):
    image = _private_image(file_field, max_width=max_width, max_height=max_height)
    content = image if image else Paragraph("Imagen no disponible", small_style)
    table = Table(
        [[content], [Paragraph(caption, small_style)]],
        colWidths=[max_width + 0.12 * inch],
        rowHeights=[max_height + 0.12 * inch, 0.28 * inch],
    )
    table.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.65, LINE),
        ("BACKGROUND", (0, 0), (-1, -1), colors.white),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("VALIGN", (0, 0), (-1, 0), "MIDDLE"),
        ("ALIGN", (0, 1), (-1, 1), "CENTER"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return table


def build_contract_pdf(contract):
    company = CompanyProfile.load()
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        leftMargin=0.62 * inch,
        rightMargin=0.62 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
        title=f"Contrato {contract.number}",
        author=company.company_name,
    )
    styles = getSampleStyleSheet()
    title = ParagraphStyle("title", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=20, leading=23, textColor=NAVY, alignment=TA_CENTER, spaceAfter=4)
    subtitle = ParagraphStyle("subtitle", parent=styles["Normal"], fontSize=9, leading=12, textColor=MUTED, alignment=TA_CENTER, spaceAfter=14)
    section = ParagraphStyle("section", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11, textColor=BLUE, spaceBefore=10, spaceAfter=6)
    body = ParagraphStyle("body", parent=styles["BodyText"], fontSize=9.2, leading=13.2, textColor=TEXT, alignment=TA_LEFT)
    label = ParagraphStyle("label", parent=body, fontName="Helvetica-Bold", fontSize=8.2, textColor=MUTED)
    value = ParagraphStyle("value", parent=body, fontSize=9)
    small = ParagraphStyle("small", parent=body, fontSize=7.6, leading=10, textColor=MUTED)
    annex_caption = ParagraphStyle("annex-caption", parent=small, fontName="Helvetica-Bold", textColor=NAVY, alignment=TA_CENTER)

    company_name = contract.company_name_snapshot or company.company_name
    company_legal = contract.company_legal_name_snapshot or company.legal_name
    company_ruc = contract.company_ruc_snapshot or company.ruc
    company_address = contract.company_address_snapshot or ", ".join(v for v in [company.address, company.city, company.province] if v)

    story = [
        Paragraph(_p(company_name).upper(), title),
        Paragraph("CONTRATO DE PRESTACIÓN DE SERVICIO DE INTERNET", ParagraphStyle("contracttitle", parent=title, fontSize=12, leading=15, textColor=BLUE)),
        Paragraph(f"{_p(company_legal)} · RUC: {_p(company_ruc)} · {_p(company_address)}", subtitle),
    ]

    info = [
        [Paragraph("Contrato", label), Paragraph(_p(contract.number), value), Paragraph("Fecha", label), Paragraph(contract.issue_date.strftime("%d/%m/%Y"), value)],
        [Paragraph("Cliente", label), Paragraph(_p(contract.display_client_name), value), Paragraph("Cédula", label), Paragraph(_p(contract.display_client_identification), value)],
        [Paragraph("Correo", label), Paragraph(_p(contract.display_client_email), value), Paragraph("Teléfono", label), Paragraph(_p(contract.display_client_phone), value)],
        [Paragraph("Dirección", label), Paragraph(_p(contract.installation_address), value), Paragraph("Tipo", label), Paragraph(_p(contract.get_customer_type_display()), value)],
    ]
    table = Table(info, colWidths=[0.85 * inch, 2.4 * inch, 0.75 * inch, 2.5 * inch])
    table.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.6, LINE), ("INNERGRID", (0, 0), (-1, -1), 0.45, LINE),
        ("BACKGROUND", (0, 0), (0, -1), SOFT), ("BACKGROUND", (2, 0), (2, -1), SOFT),
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story += [table, Spacer(1, 8), Paragraph("PLAN Y CONDICIONES COMERCIALES", section)]

    commercial = [
        [Paragraph("Plan", label), Paragraph(_p(contract.plan_name), value), Paragraph("Velocidad", label), Paragraph(_p(contract.speed), value)],
        [Paragraph("Mensualidad", label), Paragraph(_money(contract.monthly_fee), value), Paragraph("Instalación", label), Paragraph(_money(contract.installation_fee), value)],
        [Paragraph("Equipo", label), Paragraph(_p(contract.equipment_description), value), Paragraph("Modalidad", label), Paragraph(_p(contract.get_equipment_type_display()), value)],
        [Paragraph("Instalación estimada", label), Paragraph(contract.estimated_installation_date.strftime("%d/%m/%Y") if contract.estimated_installation_date else "Por coordinar", value), Paragraph("Referencia", label), Paragraph(_p(contract.location_reference), value)],
    ]
    ctable = Table(commercial, colWidths=[1.05 * inch, 2.2 * inch, 1.0 * inch, 2.25 * inch])
    ctable.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.6, LINE), ("INNERGRID", (0, 0), (-1, -1), 0.45, LINE),
        ("BACKGROUND", (0, 0), (0, -1), SOFT), ("BACKGROUND", (2, 0), (2, -1), SOFT),
        ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story += [ctable]
    if contract.commercial_notes:
        story += [Spacer(1, 7), Paragraph("Observaciones", label), Paragraph(_p(contract.commercial_notes).replace("\n", "<br/>"), body)]

    story += [Paragraph("TÉRMINOS Y CONDICIONES", section)]
    for block in (contract.display_terms or "").splitlines():
        if block.strip():
            story.append(Paragraph(_p(block), body))
            story.append(Spacer(1, 4))

    story += [Paragraph("VERIFICACIÓN Y FIRMA ELECTRÓNICA", section)]
    verification_rows = [
        [Paragraph("Documentación", label), Paragraph("Completa" if contract.documents_complete else "Pendiente", value)],
        [Paragraph("Verificación facial", label), Paragraph(_p(contract.get_facial_verification_status_display()), value)],
        [Paragraph("Prueba de vida", label), Paragraph(_p(contract.get_facial_liveness_status_display()), value)],
    ]
    if contract.biometric_consent_at:
        verification_rows.append([Paragraph("Consentimiento biométrico", label), Paragraph(contract.biometric_consent_at.strftime("%d/%m/%Y %H:%M"), value)])
    if contract.facial_verified_at:
        verification_rows.append([Paragraph("Identidad verificada", label), Paragraph(contract.facial_verified_at.strftime("%d/%m/%Y %H:%M"), value)])
    verification_table = Table(verification_rows, colWidths=[1.45 * inch, 5.05 * inch])
    verification_table.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.6, LINE), ("INNERGRID", (0, 0), (-1, -1), 0.45, LINE),
        ("BACKGROUND", (0, 0), (0, -1), SOFT), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story += [verification_table]
    if contract.privacy_consent_at:
        story.append(Spacer(1, 5))
        story.append(Paragraph("El cliente registró consentimiento para el tratamiento de la documentación e información de identidad dentro del proceso contractual.", small))

    if contract.status == "signed":
        sig = _signature_image(contract.signature_data)
        sig_cell = sig if sig else Paragraph("Firma registrada electrónicamente", value)
        signature_table = Table([
            [sig_cell, Paragraph(f"<b>Firmante:</b> {_p(contract.signed_name)}<br/><b>Fecha:</b> {contract.signed_at.strftime('%d/%m/%Y %H:%M') if contract.signed_at else '-'}<br/><b>IP:</b> {_p(contract.signed_ip)}", body)],
        ], colWidths=[2.6 * inch, 3.9 * inch])
        signature_table.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.7, LINE), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 9), ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
        ]))
        story += [Spacer(1, 8), signature_table, Spacer(1, 7), Paragraph(f"Huella de integridad del expediente: {_p(contract.integrity_hash)}", small)]
    else:
        story += [Spacer(1, 10), Paragraph("Firma del cliente: pendiente de completar mediante el enlace seguro.", body)]

    # ANEXO DOCUMENTAL: solicitado para que la cédula forme parte del PDF final.
    if contract.identity_front or contract.identity_back or contract.chest_photo or contract.facial_capture:
        story += [PageBreak(), Paragraph(_p(company_name).upper(), title)]
        story += [Paragraph("ANEXO · VERIFICACIÓN DE IDENTIDAD", ParagraphStyle("annex-title", parent=title, fontSize=13, leading=16, textColor=BLUE))]
        story += [Paragraph(f"Contrato {_p(contract.number)} · {_p(contract.display_client_name)} · Cédula {_p(contract.display_client_identification)}", subtitle)]
        story += [Paragraph("DOCUMENTO DE IDENTIDAD", section)]

        id_front = _image_box(contract.identity_front, "CÉDULA · FRONTAL", annex_caption)
        id_back = _image_box(contract.identity_back, "CÉDULA · POSTERIOR", annex_caption)
        id_table = Table([[id_front, id_back]], colWidths=[3.28 * inch, 3.28 * inch])
        id_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]))
        story += [id_table, Spacer(1, 12), Paragraph("EVIDENCIA DEL TITULAR", section)]

        personal = _image_box(contract.chest_photo, "FOTOGRAFÍA PERSONAL", annex_caption, max_width=3.0 * inch, max_height=2.35 * inch)
        face = _image_box(contract.facial_capture, "CAPTURA FACIAL DE VERIFICACIÓN", annex_caption, max_width=3.0 * inch, max_height=2.35 * inch)
        person_table = Table([[personal, face]], colWidths=[3.28 * inch, 3.28 * inch])
        person_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]))
        story += [person_table, Spacer(1, 12)]

        status_color = SUCCESS_TEXT if contract.identity_verified else WARNING_TEXT
        status_bg = SUCCESS_BG if contract.identity_verified else WARNING_BG
        status_text = "IDENTIDAD VERIFICADA" if contract.identity_verified else "VERIFICACIÓN PENDIENTE / EN REVISIÓN"
        summary = Table([
            [Paragraph(f"<b>{status_text}</b>", ParagraphStyle("verify-status", parent=body, textColor=status_color))],
            [Paragraph(f"Verificación facial: {_p(contract.get_facial_verification_status_display())} · Prueba de vida: {_p(contract.get_facial_liveness_status_display())} · Método: {_p(contract.facial_verification_method or 'No ejecutado')}", small)],
            [Paragraph("Las capturas laterales utilizadas para la prueba de vida se procesan temporalmente y no se conservan como archivos permanentes.", small)],
        ], colWidths=[6.55 * inch])
        summary.setStyle(TableStyle([
            ("BOX", (0, 0), (-1, -1), 0.7, LINE), ("BACKGROUND", (0, 0), (-1, 0), status_bg),
            ("LEFTPADDING", (0, 0), (-1, -1), 9), ("RIGHTPADDING", (0, 0), (-1, -1), 9),
            ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ]))
        story += [KeepTogether(summary)]

    doc.build(story)
    return buffer.getvalue()
