from io import BytesIO
from pathlib import Path
from typing import Any

from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfgen import canvas

PAGE_WIDTH, PAGE_HEIGHT = A4

CARD_MARGIN_X = 28
CARD_TOP = PAGE_HEIGHT - 195
CARD_BOTTOM = 135
TEXT_LEFT = 52

FONT_BOLD = "Helvetica-Bold"
FONT_ITALIC = "Helvetica-Oblique"

TITLE_SIZES = (28, 24, 20)
TITLE_MAX_LINES = 2


def fit_title(
    text: str,
    max_width: float,
    font: str = FONT_BOLD,
    sizes: tuple[int, ...] = TITLE_SIZES,
) -> tuple[list[str], int]:
    for size in sizes:
        lines = simpleSplit(text, font, size, max_width)
        if len(lines) <= TITLE_MAX_LINES:
            return lines, size
    return simpleSplit(text, font, sizes[-1], max_width), sizes[-1]


def _split_currency_parts(value: str) -> tuple[str, str]:
    cleaned = value.replace("R$", "").strip()
    if "," in cleaned:
        integer_part, cents = cleaned.split(",", 1)
        return integer_part, f",{cents[:2]}"
    return cleaned, ",00"


def _draw_white_card(pdf: canvas.Canvas) -> None:
    pdf.setFillColorRGB(1, 1, 1)
    pdf.roundRect(
        CARD_MARGIN_X,
        CARD_BOTTOM,
        PAGE_WIDTH - 2 * CARD_MARGIN_X,
        CARD_TOP - CARD_BOTTOM,
        12,
        stroke=0,
        fill=1,
    )


def _draw_title(pdf: canvas.Canvas, product: str) -> float:
    """Desenha o nome e devolve quanto o resto do cartão precisa descer."""
    pdf.setFillColorRGB(0.08, 0.08, 0.08)
    lines, size = fit_title(product.upper(), PAGE_WIDTH - 100)
    line_height = size + 2
    pdf.setFont(FONT_BOLD, size)
    y = CARD_TOP - 36
    for line in lines:
        pdf.drawCentredString(PAGE_WIDTH / 2, y, line)
        y -= line_height
    return max(len(lines) - 1, 0) * line_height


def _draw_old_price(pdf: canvas.Canvas, old_price: str, y: float) -> None:
    pdf.setFillColorRGB(0.08, 0.08, 0.08)
    pdf.setFont(FONT_BOLD, 22)
    text = f"DE: {old_price}"
    text_width = pdf.stringWidth(text, FONT_BOLD, 22)
    start_x = (PAGE_WIDTH - text_width) / 2
    pdf.drawString(start_x, y, text)
    pdf.setStrokeColorRGB(0.85, 0.1, 0.1)
    pdf.setLineWidth(3)
    pdf.line(start_x - 6, y + 2, start_x + text_width + 6, y + 18)


def _draw_cash_price(pdf: canvas.Canvas, cash_price: str, top: float) -> None:
    main_int, cents = _split_currency_parts(cash_price)

    pdf.setFillColorRGB(0.85, 0.08, 0.08)
    pdf.setFont(FONT_BOLD, 22)
    pdf.drawString(TEXT_LEFT, top - 122, "POR")
    pdf.drawString(TEXT_LEFT, top - 162, "R$:")

    pdf.setFont(FONT_BOLD, 84)
    pdf.drawString(118, top - 172, main_int)

    pdf.setFont(FONT_BOLD, 38)
    pdf.drawString(
        118 + pdf.stringWidth(main_int, FONT_BOLD, 84) + 4,
        top - 126,
        cents,
    )


def _draw_installments(pdf: canvas.Canvas, installments: list[str]) -> None:
    pdf.setFillColorRGB(0.08, 0.08, 0.08)
    pdf.setFont(FONT_BOLD, 22)
    visible = installments[:3]
    for pos, line in enumerate(visible):
        y = CARD_BOTTOM + 36 + 34 * (len(visible) - 1 - pos)
        pdf.drawString(TEXT_LEFT, y, str(line))


def _draw_warranty(pdf: canvas.Canvas, warranty: str) -> None:
    pdf.setFillColorRGB(0.08, 0.08, 0.08)
    pdf.setFont(FONT_ITALIC, 13)
    pdf.drawString(TEXT_LEFT, CARD_BOTTOM + 14, f"GARANTIA: {warranty}")


def draw_special_label(pdf: canvas.Canvas, label: dict[str, Any]) -> None:
    shift = _draw_title(pdf, str(label.get("product", "")))
    top = CARD_TOP - shift

    old_price = label.get("old_price")
    if old_price:
        _draw_old_price(pdf, str(old_price), top - 74)

    _draw_cash_price(pdf, str(label.get("cash_price", "")), top)
    _draw_installments(pdf, label.get("installments", []))

    warranty = label.get("warranty")
    if warranty:
        _draw_warranty(pdf, str(warranty))


def generate_labels_pdf_bytes(
    labels: list[dict[str, Any]],
    background_image: str | Path | None = None,
) -> BytesIO:
    if not labels:
        raise ValueError("No labels provided to generate PDF")

    bg_path = Path(background_image) if background_image else None
    bg_reader = (
        ImageReader(str(bg_path)) if bg_path is not None and bg_path.exists() else None
    )

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)

    for idx, label in enumerate(labels):
        if idx > 0:
            pdf.showPage()

        if bg_reader:
            pdf.drawImage(
                bg_reader, 0, 0, width=PAGE_WIDTH, height=PAGE_HEIGHT, mask="auto"
            )
        else:
            _draw_white_card(pdf)

        draw_special_label(pdf, label)

    pdf.save()
    buffer.seek(0)
    return buffer


def print_labels(
    labels: list[dict[str, Any]],
    background_image: str | Path | None = None,
) -> BytesIO:
    return generate_labels_pdf_bytes(labels=labels, background_image=background_image)
