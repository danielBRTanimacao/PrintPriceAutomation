from pathlib import Path

from excelFiles.excelFileManager import (
    create_fail_file,
    extract_products_from_sheet,
    load_workbook_sheets,
)
from printer.printManager import print_labels
from utils.formater import format_label_data


def run_automation(excel_file: str | Path) -> Path | None:
    sheets = load_workbook_sheets(excel_file)
    formatted_labels = []
    failed_items = []

    for sheet_name, df in sheets.items():
        products = extract_products_from_sheet(df, sheet_name)
        for item in products:
            try:
                formatted_labels.append(format_label_data(item))
            except Exception as exc:
                failed_items.append(
                    {"sheet": sheet_name, "item": item, "error": str(exc)}
                )
    # lembrar de remover essas falhas elas serao apresentadas na web devolver arquivos ao user
    if failed_items:
        ...
        # fail_path = create_fail_file(failed_items)
        # print(f"Failed items saved to: {fail_patg}")

    if formatted_labels:
        pdf_path = print_labels(formatted_labels)
        print(f"PDF generated at: {pdf_path}")
        return pdf_path

    return None


if __name__ == "__main__":
    default_file = Path("files") / "precos.xls"
    try:
        run_automation(default_file)
    except Exception as exc:
        print(f"Automation failed: {exc}")
