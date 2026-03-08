"""Read, validate, and normalize Excel (.xlsx) batch files."""

from pathlib import Path
from typing import List, Dict, Any

import openpyxl

REQUIRED_COLUMNS = {"filename", "title", "description", "keywords"}
OPTIONAL_COLUMNS = {
    "output_name", "gps_lat", "gps_long", "copyright",
    "creator", "website_url", "strip_metadata", "crop",
}
VALID_STRIP_VALUES = {"gps", "all", "none", ""}
VALID_CROP_VALUES = {"none", "center", "top", "bottom", "left", "right", ""}


def load_excel(excel_path: Path) -> List[Dict[str, Any]]:
    """
    Read the first sheet of an Excel file and return a list of validated row dicts.

    Raises ValueError on missing required columns or invalid field values.
    Raises FileNotFoundError if the file does not exist.
    Skips fully blank rows.
    """
    if not excel_path.exists():
        raise FileNotFoundError(f"Excel file not found: {excel_path}")

    try:
        wb = openpyxl.load_workbook(excel_path, read_only=True, data_only=True)
    except Exception as exc:
        raise ValueError(f"Cannot open Excel file: {exc}") from exc

    if "Batch" in wb.sheetnames:
        ws = wb["Batch"]
    else:
        ws = wb.active
    row_iter = ws.iter_rows(values_only=True)

    header_row = next(row_iter, None)
    if header_row is None:
        wb.close()
        raise ValueError("Excel file is empty or has no header row.")

    fieldnames = [
        str(cell).strip().lower() if cell is not None else ""
        for cell in header_row
    ]

    fieldnames_set = {f for f in fieldnames if f}
    missing = REQUIRED_COLUMNS - fieldnames_set
    if missing:
        wb.close()
        raise ValueError(
            f"Excel file is missing required columns: {', '.join(sorted(missing))}"
        )

    rows = []
    for line_num, raw_row in enumerate(row_iter, start=2):
        if all(cell is None or str(cell).strip() == "" for cell in raw_row):
            continue

        row = {
            key: str(val).strip() if val is not None else ""
            for key, val in zip(fieldnames, raw_row)
            if key
        }
        _validate_row(row, line_num)
        rows.append(row)

    wb.close()

    if not rows:
        raise ValueError("Excel file contains no data rows.")

    return rows


def _validate_row(row: Dict[str, str], line_num: int) -> None:
    """Raise ValueError if a row has invalid field values."""
    for col in REQUIRED_COLUMNS:
        if not row.get(col):
            raise ValueError(f"Line {line_num}: required column '{col}' is empty.")

    strip_val = row.get("strip_metadata", "").lower()
    if strip_val and strip_val not in VALID_STRIP_VALUES:
        raise ValueError(
            f"Line {line_num}: invalid strip_metadata value '{strip_val}'. "
            f"Must be one of: {', '.join(v for v in sorted(VALID_STRIP_VALUES) if v)}."
        )

    crop_val = row.get("crop", "").lower()
    if crop_val and crop_val not in VALID_CROP_VALUES:
        raise ValueError(
            f"Line {line_num}: invalid crop value '{crop_val}'. "
            f"Must be one of: {', '.join(v for v in sorted(VALID_CROP_VALUES) if v)}."
        )


def merge_with_project(rows: List[Dict[str, Any]], project: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Fill in optional per-row fields from project defaults where the row is blank.

    Project keys used: copyright, creator, website_url, strip_metadata, crop.
    """
    merged = []
    for row in rows:
        r = dict(row)
        for field in ("copyright", "creator", "website_url"):
            if not r.get(field):
                r[field] = project.get(field, "")
        if not r.get("strip_metadata"):
            r["strip_metadata"] = project.get("strip_metadata", "none")
        if not r.get("crop"):
            r["crop"] = project.get("crop", "none")
        merged.append(r)
    return merged
