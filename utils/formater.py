import math
import re
from decimal import ROUND_HALF_UP, Decimal
from numbers import Real
from typing import Any

_NUMERIC_TEXT = re.compile(r"^-?[\d.,]+$")
_THOUSANDS_ONLY = re.compile(r"^-?\d{1,3}(\.\d{3})+$")
_PROMOTION_SUFFIX = re.compile(r"\s*-\s*PROMOÇÃO\s*$", re.IGNORECASE)


def to_float(value: Any) -> float:
    if value is None or isinstance(value, bool):
        raise TypeError(f"Expected int, float, or str, got {type(value).__name__}")

    if isinstance(value, Real):
        number = float(value)
        if math.isnan(number) or math.isinf(number):
            raise ValueError(f"Invalid numeric value: {value!r}")
        return number

    if isinstance(value, str):
        text = value.replace("R$", "").strip()
        if not _NUMERIC_TEXT.fullmatch(text):
            raise ValueError(f"Invalid monetary string: {value!r}")

        if "," in text and "." in text:
            if text.rfind(",") > text.rfind("."):
                text = text.replace(".", "").replace(",", ".")
            else:
                text = text.replace(",", "")
        elif "," in text:
            text = text.replace(",", ".")
        elif _THOUSANDS_ONLY.fullmatch(text):
            text = text.replace(".", "")

        try:
            number = float(text)
        except ValueError as exc:
            raise ValueError(f"Invalid monetary string: {value!r}") from exc
        if math.isnan(number) or math.isinf(number):
            raise ValueError(f"Invalid monetary value: {value!r}")
        return number

    raise TypeError(f"Expected int, float, or str, got {type(value).__name__}")


def format_brl_currency(value: Any, include_symbol: bool = True) -> str:
    amount = to_float(value)
    rounded = Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    sign = "-" if rounded < 0 else ""
    integer_part, decimal_part = f"{abs(rounded):.2f}".split(".")
    grouped_int = re.sub(r"(?<=\d)(?=(?:\d{3})+$)", ".", integer_part)
    formatted = f"{grouped_int},{decimal_part}"
    return f"{sign}R$ {formatted}" if include_symbol else f"{sign}{formatted}"


def format_product_title(title: Any) -> str:
    if title is None or not str(title).strip():
        raise ValueError("Product name is empty")
    normalized = re.sub(r"\s+", " ", str(title).strip())
    cleaned = _PROMOTION_SUFFIX.sub("", normalized).strip()
    if not cleaned:
        raise ValueError("Product name is empty")
    return cleaned


def format_installment_option(count: Any, installment_value: Any) -> str | None:
    count_number = to_float(count)
    if not count_number.is_integer():
        raise ValueError(f"Invalid installment count: {count!r}")

    total_payments = int(count_number)
    if total_payments < 2:
        return None

    value = to_float(installment_value)
    if value <= 0:
        raise ValueError("Installment value must be greater than zero")

    return (
        f"1+{total_payments - 1} X {format_brl_currency(value, include_symbol=False)}"
    )


def _format_old_price(raw_old: Any, cash_value: float) -> str | None:
    if raw_old is None:
        return None
    try:
        old_value = to_float(raw_old)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid old price: {raw_old!r}") from exc
    if round(old_value, 2) <= round(cash_value, 2):
        return None
    return format_brl_currency(old_value, include_symbol=False)


def format_label_data(record: dict[str, Any]) -> dict[str, Any]:
    product_title = format_product_title(record.get("product"))

    raw_cash_price = record.get("cash_price")
    if raw_cash_price is None:
        raise ValueError("Missing cash price")
    try:
        cash_value = to_float(raw_cash_price)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid cash price: {raw_cash_price!r}") from exc
    if cash_value <= 0:
        raise ValueError("Cash price must be greater than zero")

    installment_lines: list[str] = []
    for option in record.get("installments", []):
        if not isinstance(option, dict):
            continue
        try:
            line = format_installment_option(
                option.get("count"), option.get("installment_value")
            )
        except (TypeError, ValueError) as exc:
            raise ValueError(
                f"Invalid installment ({option.get('count')}x): "
                f"{option.get('installment_value')!r}"
            ) from exc
        if line:
            installment_lines.append(line)

    warranty = record.get("warranty")
    formatted_warranty = (
        str(warranty).strip()
        if warranty is not None and str(warranty).strip()
        else None
    )

    return {
        "sheet": str(record.get("sheet", "")).strip(),
        "campaign": str(record.get("campaign", "")).strip(),
        "product": product_title,
        "cash_price": format_brl_currency(cash_value),
        "old_price": _format_old_price(record.get("old_price"), cash_value),
        "installments": installment_lines,
        "warranty": formatted_warranty,
    }
