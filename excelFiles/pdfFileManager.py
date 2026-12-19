from pathlib import Path
import re
from typing import Any

from pypdf import PdfReader


def _clean_money(text: str) -> str | None:
    match = re.search(r"R\$\s*([\d.]+,\d{2})", text)
    return match.group(1) if match else None


def extract_products_from_pdf(file_path: str | Path) -> list[dict[str, Any]]:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF file not found: {path}")

    reader = PdfReader(str(path))
    lines: list[str] = []
    for page in reader.pages:
        raw_text = page.extract_text() or ""
        for line in raw_text.splitlines():
            cleaned = re.sub(r"\s+", " ", line).strip()
            if cleaned:
                lines.append(cleaned)

    campaign = lines[0] if lines else ""
    products: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    title_buffer: list[str] = []
    in_header_zone = True

    ignore_tokens = (
        "DESC. MINIMO",
        "DESC. MAXIMO",
        "DESC. MAXI",
        "DATA/PREÇO",
        "GARANTIA",
        "TAXA A.M",
        "TAXA A.A",
        "#DIV/0!",
        "00/01/1900",
    )

    i = 0
    while i < len(lines):
        line = lines[i]
        upper = line.upper()

        if any(token in upper for token in ignore_tokens):
            i += 1
            continue

        if upper.startswith("Á VISTA"):
            if current and current.get("cash_price") is not None:
                products.append(current)

            title = " ".join(title_buffer).strip()
            title_buffer = []
            in_header_zone = False

            window = " ".join(lines[i : min(i + 4, len(lines))])
            cash_price = _clean_money(window)

            current = {
                "sheet": path.stem,
                "campaign": campaign,
                "product": title or path.stem,
                "old_price": None,
                "cash_price": cash_price,
                "installments": [],
                "price_date": None,
                "warranty": None,
            }
            i += 1
            continue

        if current is None:
            if not in_header_zone or "PROMOÇÃO" in upper or len(line) > 18:
                title_buffer.append(line)
            i += 1
            continue

        if re.fullmatch(r"(?:1\+\d+|8|10|12)", line):
            next_val = _clean_money(lines[i + 1]) if i + 1 < len(lines) else None
            next_tot = _clean_money(lines[i + 2]) if i + 2 < len(lines) else None
            if next_val:
                current["installments"].append(
                    {
                        "count": line,
                        "installment_value": next_val,
                        "total_value": next_tot,
                    }
                )
            i += 1
            continue

        if re.fullmatch(r"\d+\s*ANO(?:S)?", upper):
            current["warranty"] = line
            i += 1
            continue

        if "PROMOÇÃO" in upper or (
            current.get("installments")
            and len(line) > 12
            and "R$" not in line
            and "%" not in line
        ):
            products.append(current)
            current = None
            title_buffer = [line]
            i += 1
            continue

        i += 1

    if current and current.get("cash_price") is not None:
        products.append(current)

    return products
