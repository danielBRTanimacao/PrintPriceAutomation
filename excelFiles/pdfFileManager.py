from pathlib import Path
import re
from typing import Any

from pypdf import PdfReader


def extract_products_from_pdf(file_path: str | Path) -> list[dict[str, Any]]:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF file not found: {path}")

    reader = PdfReader(str(path))
    full_text = "\n".join(page.extract_text() or "" for page in reader.pages)
    lines = [
        re.sub(r"\s+", " ", line).strip()
        for line in full_text.splitlines()
        if line.strip()
    ]

    campaign = lines[0] if lines else ""
    products: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None

    for i, line in enumerate(lines):
        upper_line = line.upper()

        if "PROMOÇÃO" in upper_line and "Á VISTA" not in upper_line:
            if current and current.get("cash_price") is not None:
                products.append(current)
            current = {
                "sheet": path.stem,
                "campaign": campaign,
                "product": line,
                "cash_price": None,
                "installments": [],
                "price_date": None,
                "warranty": None,
            }
            continue

        if current is None:
            continue

        if upper_line.startswith("Á VISTA"):
            window = " ".join(lines[i : i + 4])
            match = re.search(r"R\$\s*([\d.]+,\d{2})", window)
            if match:
                current["cash_price"] = match.group(1)

        if re.fullmatch(r"(8|10|12)", line) and i + 2 < len(lines):
            val_match = re.search(r"R\$\s*([\d.]+,\d{2})", lines[i + 1])
            tot_match = re.search(r"R\$\s*([\d.]+,\d{2})", lines[i + 2])
            if val_match:
                current["installments"].append(
                    {
                        "count": int(line),
                        "installment_value": val_match.group(1),
                        "total_value": tot_match.group(1) if tot_match else None,
                    }
                )

        if "ANO" in upper_line and "GARANTIA" not in upper_line:
            current["warranty"] = line

    if current and current.get("cash_price") is not None:
        products.append(current)

    return products
