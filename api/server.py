import os
import tempfile
from io import BytesIO
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
from PIL import Image
from werkzeug.utils import secure_filename

from excelFiles.excelFileManager import (
    extract_products_from_sheet,
    load_workbook_sheets,
)
from printer.printManager import print_labels
from utils.formater import format_label_data

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024

ALLOWED_EXTENSIONS = {".xls", ".xlsx"}
ALLOWED_BG_EXTENSIONS = {".png", ".jpg", ".jpeg"}
A4_RATIO = 1.4142
A4_TOLERANCE = 0.03


def error_response(message: str, status: int):
    return jsonify({"errors": [{"message": message}]}), status


@app.errorhandler(413)
def file_too_large(_exc):
    return error_response("File too large (max 25 MB)", 413)


def has_allowed_extension(filename: str) -> bool:
    return Path(filename).suffix.lower() in ALLOWED_EXTENSIONS


def validate_background(path: Path) -> None:
    try:
        with Image.open(path) as img:
            width, height = img.size
    except OSError as exc:
        raise ValueError("Background file is not a valid image") from exc

    if abs(height / width - A4_RATIO) > A4_TOLERANCE:
        raise ValueError(
            f"Background image ({width}x{height}) is not A4 portrait "
            "(expected ratio 1:1.414)"
        )


def process_uploaded_file(
    file_path: Path,
    background_image: Path | None = None,
) -> tuple[BytesIO | None, list[dict[str, Any]]]:
    try:
        sheets = load_workbook_sheets(file_path)
    except FileNotFoundError:
        raise
    except Exception as exc:
        raise ValueError(
            "Could not read the spreadsheet. Make sure it is a valid .xls or .xlsx file."
        ) from exc

    failed_items: list[dict[str, Any]] = []
    raw_products: list[dict[str, Any]] = []

    for sheet_name, df in sheets.items():
        if df.empty:
            continue
        try:
            raw_products.extend(extract_products_from_sheet(df, sheet_name))
        except (IndexError, KeyError, ValueError, TypeError) as exc:
            failed_items.append(
                {
                    "sheet": str(sheet_name),
                    "row": None,
                    "product": "",
                    "message": f"Could not read this sheet: {exc}",
                }
            )

    formatted_labels: list[dict[str, Any]] = []

    for item in raw_products:
        try:
            formatted_labels.append(format_label_data(item))
        except (ValueError, TypeError) as exc:
            failed_items.append(
                {
                    "sheet": str(item.get("sheet", "")),
                    "row": item.get("row"),
                    "product": str(item.get("product", "")),
                    "message": str(exc),
                }
            )

    if failed_items:
        return None, failed_items
    if not formatted_labels:
        raise ValueError("No products found in the spreadsheet")

    pdf_buffer = print_labels(formatted_labels, background_image=background_image)
    return pdf_buffer, []


@app.post("/api/generate-labels")
def generate_labels():
    if "file" not in request.files:
        return error_response("Missing 'file' field in multipart request", 400)

    uploaded = request.files["file"]
    if not uploaded or not uploaded.filename:
        return error_response("No file selected", 400)

    safe_name = secure_filename(uploaded.filename)
    if not has_allowed_extension(safe_name):
        return error_response("Unsupported file extension. Use .xls or .xlsx", 400)

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        input_path = tmp_path / safe_name
        uploaded.save(input_path)

        background_path: Path | None = None
        bg_uploaded = request.files.get("background")
        if bg_uploaded and bg_uploaded.filename:
            bg_safe_name = secure_filename(bg_uploaded.filename)
            if Path(bg_safe_name).suffix.lower() not in ALLOWED_BG_EXTENSIONS:
                return error_response(
                    "Unsupported background format. Use .png, .jpg or .jpeg", 400
                )
            background_path = tmp_path / f"bg_{bg_safe_name}"
            bg_uploaded.save(background_path)

        try:
            if background_path:
                validate_background(background_path)
            pdf_buffer, failed_items = process_uploaded_file(
                input_path,
                background_image=background_path,
            )
        except (FileNotFoundError, ValueError, TypeError, OSError) as exc:
            return error_response(str(exc), 422)

        if failed_items:
            return jsonify({"errors": failed_items}), 422

        download_name = f"{Path(safe_name).stem}_labels.pdf"
        return send_file(
            pdf_buffer,
            mimetype="application/pdf",
            as_attachment=False,
            download_name=download_name,
        )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=os.getenv("FLASK_DEBUG") == "1")
