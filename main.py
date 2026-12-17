from pathlib import Path
from typing import Any

from excelFiles.excelFileManager import (
    extract_products_from_sheet,
    load_workbook_sheets,
)
from printer.printManager import print_labels
from utils.formater import format_label_data


def run_automation(
    excel_file: str | Path,
    output_dir: str | Path = "files",
) -> dict[str, Any]:
    sheets = load_workbook_sheets(excel_file)
    formatted_labels: list[dict[str, Any]] = []
    failed_items: list[dict[str, Any]] = []

    for sheet_name, df in sheets.items():
        products = extract_products_from_sheet(df, sheet_name)
        for item in products:
            try:
                formatted_labels.append(format_label_data(item))
            except (ValueError, TypeError) as exc:
                failed_items.append(
                    {
                        "sheet": sheet_name,
                        "product": str(item.get("product", "")),
                        "error": str(exc),
                    }
                )

    pdf_path: Path | None = None
    if formatted_labels:
        pdf_path = print_labels(formatted_labels, output_dir=output_dir)

    return {
        "pdf_path": pdf_path,
        "labels_count": len(formatted_labels),
        "failed_items": failed_items,
    }


if __name__ == "__main__":
    default_file = Path("files") / "precos.xls"
    try:
        result = run_automation(default_file)
        if result["pdf_path"]:
            print(f"PDF generated at: {result['pdf_path']}")
        if result["failed_items"]:
            print(f"Failed items: {len(result['failed_items'])}")
    except (FileNotFoundError, ValueError, OSError) as exc:
        print(f"Automation failed: {exc}")
