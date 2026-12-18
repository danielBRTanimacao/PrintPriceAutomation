from io import BytesIO
from typing import Any

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas


def generate_labels_pdf_bytes(labels: list[dict[str, Any]]) -> BytesIO:
    if not labels:
        raise ValueError("No labels provided to generate PDF")

    buffer = BytesIO()
    page_width, page_height = A4
    margin_x = 12 * mm
    margin_y = 12 * mm
    card_width = page_width - (2 * margin_x)
    card_height = page_height - (2 * margin_y)

    pdf = canvas.Canvas(buffer, pagesize=A4)

    for idx, label in enumerate(labels):
        if idx > 0:
            pdf.showPage()

        x = margin_x
        y = margin_y

        pdf.setLineWidth(1.5)
        pdf.rect(x, y, card_width, card_height)

        padding = 12 * mm
        cursor_y = y + card_height - padding - 18

        pdf.setFont("Helvetica-Bold", 14)
        sheet_text = str(label.get("sheet", ""))
        pdf.drawString(x + padding, cursor_y, sheet_text)

        cursor_y -= 36
        pdf.setFont("Helvetica-Bold", 24)
        product_text = str(label.get("product", ""))
        pdf.drawString(x + padding, cursor_y, product_text)

        cursor_y -= 72
        pdf.setFont("Helvetica-Bold", 48)
        cash_text = f"À VISTA: {label.get('cash_price', '')}"
        pdf.drawString(x + padding, cursor_y, cash_text)

        cursor_y -= 42
        pdf.setFont("Helvetica", 20)
        installments = label.get("installments", [])
        for inst in installments:
            pdf.drawString(x + padding, cursor_y, str(inst))
            cursor_y -= 28

        warranty = label.get("warranty")
        if warranty:
            pdf.setFont("Helvetica-Oblique", 14)
            pdf.drawString(x + padding, y + padding, f"GARANTIA: {warranty}")

    pdf.save()
    buffer.seek(0)
    return buffer


def print_labels(labels: list[dict[str, Any]]) -> BytesIO:
    return generate_labels_pdf_bytes(labels=labels)
