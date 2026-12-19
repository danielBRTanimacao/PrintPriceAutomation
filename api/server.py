from io import BytesIO
from pathlib import Path
import tempfile
from typing import Any

from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
from werkzeug.utils import secure_filename

from excelFiles.excelFileManager import (
    extract_products_from_sheet,
    load_workbook_sheets,
)
from excelFiles.pdfFileManager import extract_products_from_pdf
from printer.printManager import print_labels
from utils.formater import format_label_data

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

ALLOWED_EXTENSIONS = {".xls", ".xlsx", ".pdf"}


def has_allowed_extension(filename: str) -> bool:
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


def process_uploaded_file(file_path: Path) -> tuple[BytesIO, list[dict[str, Any]]]:
    suffix = file_path.suffix.lower()
    raw_products: list[dict[str, Any]] = []

    if suffix in {".xls", ".xlsx"}:
        sheets = load_workbook_sheets(file_path)
        for sheet_name, df in sheets.items():
            raw_products.extend(extract_products_from_sheet(df, sheet_name))
    elif suffix == ".pdf":
        raw_products = extract_products_from_pdf(file_path)
    else:
        raise ValueError(f"Unsupported input format for label generation: {suffix}")

    formatted_labels: list[dict[str, Any]] = []
    failed_items: list[dict[str, Any]] = []

    for item in raw_products:
        try:
            formatted_labels.append(format_label_data(item))
        except (ValueError, TypeError) as exc:
            failed_items.append(
                {
                    "sheet": str(item.get("sheet", "")),
                    "product": str(item.get("product", "")),
                    "error": str(exc),
                }
            )

    if not formatted_labels:
        raise ValueError("No valid labels could be formatted from the uploaded file")

    pdf_buffer = print_labels(formatted_labels)
    return pdf_buffer, failed_items


@app.post("/api/generate-labels")
def generate_labels():
    if "file" not in request.files:
        return jsonify({"error": "Missing 'file' field in multipart request"}), 400

    uploaded = request.files["file"]
    if not uploaded or not uploaded.filename:
        return jsonify({"error": "No file selected"}), 400

    safe_name = secure_filename(uploaded.filename)
    if not has_allowed_extension(safe_name):
        return jsonify({"error": "Unsupported file extension"}), 400

    with tempfile.TemporaryDirectory() as tmp_dir:
        input_path = Path(tmp_dir) / safe_name
        uploaded.save(input_path)

        try:
            pdf_buffer, failed_items = process_uploaded_file(input_path)
        except (FileNotFoundError, ValueError, TypeError, OSError) as exc:
            return jsonify({"error": str(exc)}), 422

        download_name = f"{Path(safe_name).stem}_labels.pdf"
        response = send_file(
            pdf_buffer,
            mimetype="application/pdf",
            as_attachment=False,
            download_name=download_name,
        )
        response.headers["X-Failed-Count"] = str(len(failed_items))
        return response


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)
