from io import BytesIO
from pathlib import Path
from typing import Any

from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas

from reportlab.lib.utils import ImageReader, simpleSplit


def fit_title(text, max_width, font="Helvetica-Bold", sizes=(28, 24, 20)):
    for size in sizes:
        lines = simpleSplit(text, font, size, max_width)
        if len(lines) <= 2:
            return lines, size
    return simpleSplit(text, font, sizes[-1], max_width), sizes[-1]


def _split_currency_parts(value: str) -> tuple[str, str]:
    cleaned = value.replace("R$", "").strip()
    if "," in cleaned:
        integer_part, cents = cleaned.split(",", 1)
        return integer_part, f",{cents[:2]}"
    return cleaned, ",00"


def generate_labels_pdf_bytes(
    labels: list[dict[str, Any]],
    background_image: str | Path | None = None,
) -> BytesIO:
    if not labels:
        raise ValueError("No labels provided to generate PDF")

    buffer = BytesIO()
    page_width, page_height = A4
    bg_path = Path(background_image) if background_image else None
    has_bg = bool(bg_path and bg_path.exists())
    bg_reader = ImageReader(str(bg_path)) if has_bg else None

    pdf = canvas.Canvas(buffer, pagesize=A4)

    for idx, label in enumerate(labels):
        if idx > 0:
            pdf.showPage()

        if bg_reader:
            pdf.drawImage(
                bg_reader, 0, 0, width=page_width, height=page_height, mask="auto"
            )
        else:
            pdf.setFillColorRGB(1, 1, 1)
            pdf.roundRect(
                28,
                card_bottom,
                page_width - 56,
                card_top - card_bottom,
                12,
                stroke=0,
                fill=1,
            )

        card_top = page_height - 195
        card_bottom = 135

        pdf.setFillColorRGB(1, 1, 1)
        pdf.roundRect(
            28,
            card_bottom,
            page_width - 56,
            card_top - card_bottom,
            12,
            stroke=0,
            fill=1,
        )

        pdf.setFillColorRGB(0.08, 0.08, 0.08)
        product_text = str(label.get("product", "")).upper()
        lines, size = fit_title(product_text, page_width - 100)
        pdf.setFont("Helvetica-Bold", size)
        y = card_top - 36
        for line in lines:
            pdf.drawCentredString(page_width / 2, y, line)
            y -= size + 2

        old_price = label.get("old_price")
        if old_price:
            pdf.setFont("Helvetica-Bold", 22)
            de_text = f"DE: {old_price}"
            text_width = pdf.stringWidth(de_text, "Helvetica-Bold", 22)
            start_x = (page_width - text_width) / 2
            y_old = card_top - 74
            pdf.drawString(start_x, y_old, de_text)
            pdf.setStrokeColorRGB(0.85, 0.1, 0.1)
            pdf.setLineWidth(3)
            pdf.line(start_x - 6, y_old + 2, start_x + text_width + 6, y_old + 18)

        cash_raw = str(label.get("cash_price", ""))
        main_int, cents = _split_currency_parts(cash_raw)

        pdf.setFillColorRGB(0.85, 0.08, 0.08)
        pdf.setFont("Helvetica-Bold", 22)
        pdf.drawString(52, card_top - 122, "POR")
        pdf.drawString(52, card_top - 162, "R$:")

        pdf.setFont("Helvetica-Bold", 84)
        pdf.drawString(118, card_top - 172, main_int)

        pdf.setFont("Helvetica-Bold", 38)
        pdf.drawString(
            118 + pdf.stringWidth(main_int, "Helvetica-Bold", 84) + 4,
            card_top - 126,
            cents,
        )

        pdf.setFillColorRGB(0.08, 0.08, 0.08)
        pdf.setFont("Helvetica-Bold", 22)
        installments = label.get("installments", [])
        y_inst = card_bottom + 98
        for inst in installments[:3]:
            pdf.drawString(52, y_inst, str(inst))
            y_inst -= 34

        warranty = label.get("warranty")
        if warranty:
            pdf.setFont("Helvetica-Oblique", 13)
            pdf.drawString(52, card_bottom + 14, f"GARANTIA: {warranty}")

    pdf.save()
    buffer.seek(0)
    return buffer


def print_labels(
    labels: list[dict[str, Any]],
    background_image: str | Path | None = None,
) -> BytesIO:
    return generate_labels_pdf_bytes(labels=labels, background_image=background_image)
