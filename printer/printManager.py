from datetime import datetime
from pathlib import Path
from typing import Any

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas


def generate_labels_pdf(
    labels: list[dict[str, Any]],
    output_dir: str | Path = "files",
    columns: int = 2,
    rows_per_page: int = 4,
) -> Path:
    if not labels:
        raise ValueError("No labels provided to generate PDF")

    target_dir = Path(output_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    pdf_path = target_dir / f"price_labels_{timestamp}.pdf"

    page_width, page_height = A4
    margin_x = 10 * mm
    margin_y = 10 * mm
    gap_x = 6 * mm
    gap_y = 6 * mm

    usable_width = page_width - (2 * margin_x) - ((columns - 1) * gap_x)
    usable_height = page_height - (2 * margin_y) - ((rows_per_page - 1) * gap_y)
    card_width = usable_width / columns
    card_height = usable_height / rows_per_page

    pdf = canvas.Canvas(str(pdf_path), pagesize=A4)
    labels_per_page = columns * rows_per_page

    for idx, label in enumerate(labels):
        if idx > 0 and idx % labels_per_page == 0:
            pdf.showPage()

        slot = idx % labels_per_page
        row = slot // columns
        col = slot % columns

        x = margin_x + col * (card_width + gap_x)
        y = page_height - margin_y - ((row + 1) * card_height) - (row * gap_y)

        pdf.setLineWidth(1)
        pdf.rect(x, y, card_width, card_height)

        padding = 5 * mm
        cursor_y = y + card_height - padding - 10

        pdf.setFont("Helvetica-Bold", 7)
        sheet_text = str(label.get("sheet", ""))[:45]
        pdf.drawString(x + padding, cursor_y, sheet_text)

        cursor_y -= 14
        pdf.setFont("Helvetica-Bold", 9)
        product_text = str(label.get("product", ""))
        pdf.drawString(x + padding, cursor_y, product_text[:44])

        cursor_y -= 26
        pdf.setFont("Helvetica-Bold", 20)
        cash_text = f"À VISTA: {label.get('cash_price', '')}"
        pdf.drawString(x + padding, cursor_y, cash_text)

        cursor_y -= 16
        pdf.setFont("Helvetica", 9)
        installments = label.get("installments", [])
        for inst in installments[:3]:
            pdf.drawString(x + padding, cursor_y, str(inst))
            cursor_y -= 12

        warranty = label.get("warranty")
        if warranty:
            pdf.setFont("Helvetica-Oblique", 8)
            pdf.drawString(x + padding, y + padding, f"GARANTIA: {warranty}")

    pdf.save()
    return pdf_path


def print_labels(
    labels: list[dict[str, Any]],
    output_dir: str | Path = "files",
) -> Path:
    return generate_labels_pdf(labels=labels, output_dir=output_dir)
