import csv
from datetime import datetime, time
from pathlib import Path
from typing import Any

import pandas as pd


def read_excel_file(
    file_path: str | Path, sheet_name: str | int | None = 0
) -> pd.DataFrame | dict[str, pd.DataFrame]:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Excel file not found: {path}")
    return pd.read_excel(path, sheet_name=sheet_name)


def load_workbook_sheets(file_path: str | Path) -> dict[str, pd.DataFrame]:
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Excel file not found: {path}")
    with pd.ExcelFile(path) as excel:
        return {sheet: excel.parse(sheet) for sheet in excel.sheet_names}


def extract_products_from_sheet(
    df: pd.DataFrame, sheet_name: str
) -> list[dict[str, Any]]:
    products: list[dict[str, Any]] = []
    campaign_header = str(df.columns[0]).strip()

    for start_idx in range(1, len(df), 12):
        block = df.iloc[start_idx : start_idx + 12]
        if block.isna().all().all():
            continue

        product_name = block.iloc[0, 1] if len(block) > 0 else None
        if pd.isna(product_name) or not str(product_name).strip():
            continue

        cash_price = None
        installments: list[dict[str, Any]] = []
        price_date: str | None = None
        warranty: str | None = None

        for _, row in block.iterrows():
            col1 = row.iloc[1] if len(row) > 1 else None
            col2 = row.iloc[2] if len(row) > 2 else None
            col3 = row.iloc[3] if len(row) > 3 else None
            col5 = row.iloc[5] if len(row) > 5 else None

            if isinstance(col1, str) and col1.strip().upper() == "Á VISTA":
                cash_price = None if pd.isna(col2) else col2

            if isinstance(col1, (int, float)) and not isinstance(col1, bool):
                if not pd.isna(col1) and not pd.isna(col2):
                    count = int(col1)
                    if count > 0:
                        installments.append(
                            {
                                "count": count,
                                "installment_value": col2,
                                "total_value": None if pd.isna(col3) else col3,
                            }
                        )

            if isinstance(col5, datetime):
                price_date = col5.strftime("%Y-%m-%d")
            elif isinstance(col5, time):
                price_date = col5.strftime("%H:%M")
            elif isinstance(col5, str) and "ANO" in col5.upper():
                warranty = col5.strip()

        products.append(
            {
                "sheet": sheet_name,
                "campaign": campaign_header,
                "product": str(product_name).strip(),
                "cash_price": cash_price,
                "installments": installments,
                "price_date": price_date,
                "warranty": warranty,
            }
        )

    return products


def create_fail_file(
    failed_items: list[dict[str, Any]],
    output_dir: str | Path = "files",
) -> Path:
    target_dir = Path(output_dir)
    target_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    fail_path = target_dir / f"failed_labels_{timestamp}.csv"

    with fail_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=["sheet", "error", "item"])
        writer.writeheader()
        for entry in failed_items:
            writer.writerow(
                {
                    "sheet": str(entry.get("sheet", "")),
                    "error": str(entry.get("error", "")),
                    "item": str(entry.get("item", "")),
                }
            )

    return fail_path
