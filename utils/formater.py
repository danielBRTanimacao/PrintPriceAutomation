from decimal import Decimal, ROUND_HALF_UP
import math
import re
from typing import Any


def to_float(value: float | str | None) -> float:
    if value is None or isinstance(value, bool):
        raise TypeError(f"Expected int, float, or str, got {type(value).__name__}")

    if isinstance(value, (int, float)):
        number = float(value)
        if math.isnan(number) or math.isinf(number):
            raise ValueError(f"Invalid numeric value: {value!r}")
        return number

    if isinstance(value, str):
        cleaned = re.sub(r"[^\d,.-]", "", value.strip())
        if not cleaned or cleaned in {"-", ".", ","}:
            raise ValueError(f"Invalid monetary string: {value!r}")

        if "," in cleaned and "." in cleaned:
            if cleaned.rfind(",") > cleaned.rfind("."):
                cleaned = cleaned.replace(".", "").replace(",", ".")
            else:
                cleaned = cleaned.replace(",", "")
        elif "," in cleaned:
            cleaned = cleaned.replace(",", ".")

        number = float(cleaned)
        if math.isnan(number) or math.isinf(number):
            raise ValueError(f"Invalid monetary value: {value!r}")
        return number

    raise TypeError(f"Expected int, float, or str, got {type(value).__name__}")


def format_brl_currency(value: float | str, include_symbol: bool = True) -> str:
    amount = to_float(value)
    rounded = Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    sign = "-" if rounded < 0 else ""
    abs_text = f"{abs(rounded):.2f}"
    integer_part, decimal_part = abs_text.split(".")
    grouped_int = re.sub(r"(?<=\d)(?=(?:\d{3})+$)", ".", integer_part)
    formatted = f"{sign}{grouped_int},{decimal_part}"
    if include_symbol:
        return f"{sign}R$ {grouped_int},{decimal_part}"
    return formatted


def format_product_title(title: str | None) -> str:
    if title is None or not str(title).strip():
        raise ValueError("Nome do produto vazio")
    normalized = re.sub(r"\s+", " ", str(title).strip())
    return re.sub(r"\s*-\s*PROMOÇÃO\s*$", "", normalized, flags=re.IGNORECASE)


def format_installment_option(
    installments: float | str | None,
    installment_value: float | str | None,
) -> str | None:
    if installments is None or installment_value is None:
        return None
    try:
        count_float = to_float(installments)
        value_float = to_float(installment_value)
    except (TypeError, ValueError):
        return None

    count = int(count_float)
    if count < 2:
        return None
    return f"1+{count - 1} X {format_brl_currency(value_float, include_symbol=False)}"
    return f"{count}x de {format_brl_currency(value_float)}"


def format_label_data(record: dict[str, Any]) -> dict[str, Any]:
    product_title = format_product_title(record.get("product"))
    raw_cash_price = record.get("cash_price")
    if raw_cash_price is None:
        raise ValueError(f"Missing cash price for product: {product_title}")

    installment_lines: list[str] = []
    for option in record.get("installments", []):
        if isinstance(option, dict):
            line = format_installment_option(
                option.get("count"),
                option.get("installment_value"),
            )
            if line:
                installment_lines.append(line)

    warranty = record.get("warranty")
    formatted_warranty = (
        str(warranty).strip()
        if warranty is not None and str(warranty).strip()
        else None
    )
    raw_old = record.get("old_price")
    old_price = None
    if raw_old is not None and to_float(raw_old) > to_float(raw_cash_price):
        old_price = format_brl_currency(raw_old, include_symbol=False)

    return {
        "old_price": old_price,
        "sheet": str(record.get("sheet", "")).strip(),
        "campaign": str(record.get("campaign", "")).strip(),
        "product": product_title,
        "cash_price": format_brl_currency(raw_cash_price),
        "installments": installment_lines,
        "warranty": formatted_warranty,
    }
