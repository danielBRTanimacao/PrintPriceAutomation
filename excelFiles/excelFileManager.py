import re
import unicodedata
from numbers import Real
from pathlib import Path
from typing import Any

import pandas as pd

NAME_COL = 1
VALUE_COL = 2
TOTAL_COL = 3
WARRANTY_COL = 5

CASH_LABEL = "A VISTA"
WARRANTY_PATTERN = re.compile(r"^\s*\d+\s*ANOS?\s*$", re.IGNORECASE)


def load_workbook_sheets(file_path: str | Path) -> dict[str, pd.DataFrame]:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Excel file not found: {path}")
    with pd.ExcelFile(path) as excel:
        return {sheet: excel.parse(sheet) for sheet in excel.sheet_names}


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return decomposed.encode("ascii", "ignore").decode("ascii").upper().strip()


def _cell(df: pd.DataFrame, row: int, col: int) -> Any:
    if col >= df.shape[1]:
        return None
    value = df.iat[row, col]
    return None if pd.isna(value) else value


def _is_cash_row(value: Any) -> bool:
    return isinstance(value, str) and _normalize(value) == CASH_LABEL


def _as_count(value: Any) -> int | None:
    if value is None or isinstance(value, bool) or not isinstance(value, Real):
        return None
    number = float(value)
    return int(number) if number.is_integer() else None


def _find_name_row(df: pd.DataFrame, cash_row: int, lower_bound: int) -> int | None:
    for idx in range(cash_row - 1, lower_bound - 1, -1):
        value = _cell(df, idx, NAME_COL)
        if isinstance(value, str) and value.strip():
            return idx
    return None


def extract_products_from_sheet(
    df: pd.DataFrame, sheet_name: str
) -> list[dict[str, Any]]:
    campaign_header = str(df.columns[0]).strip()

    cash_rows = [
        idx for idx in range(len(df)) if _is_cash_row(_cell(df, idx, NAME_COL))
    ]

    name_rows: list[int | None] = []
    previous_cash_row = -1
    for cash_row in cash_rows:
        name_rows.append(_find_name_row(df, cash_row, previous_cash_row + 1))
        previous_cash_row = cash_row

    products: list[dict[str, Any]] = []

    for pos, cash_row in enumerate(cash_rows):
        name_row = name_rows[pos]
        block_start = name_row if name_row is not None else cash_row

        if pos + 1 < len(cash_rows):
            next_name_row = name_rows[pos + 1]
            block_end = (
                next_name_row if next_name_row is not None else cash_rows[pos + 1]
            )
        else:
            block_end = len(df)

        product_name = _cell(df, name_row, NAME_COL) if name_row is not None else None
        cash_price = _cell(df, cash_row, VALUE_COL)

        installments: list[dict[str, Any]] = []
        warranty: str | None = None

        for idx in range(block_start, block_end):
            if idx > cash_row:
                count = _as_count(_cell(df, idx, NAME_COL))
                value = _cell(df, idx, VALUE_COL)
                if count is not None and count > 0:
                    installments.append(
                        {
                            "count": count,
                            "installment_value": value,
                            "total_value": _cell(df, idx, TOTAL_COL),
                        }
                    )

            warranty_cell = _cell(df, idx, WARRANTY_COL)
            if isinstance(warranty_cell, str) and WARRANTY_PATTERN.match(warranty_cell):
                warranty = warranty_cell.strip()

        products.append(
            {
                "row": (name_row if name_row is not None else cash_row) + 2,
                "sheet": sheet_name,
                "campaign": campaign_header,
                "product": str(product_name).strip() if product_name else "",
                "cash_price": cash_price,
                "installments": installments,
                "warranty": warranty,
            }
        )

    return products
