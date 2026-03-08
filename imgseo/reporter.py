"""Write processing_report.tsv after a batch run."""

import csv
from dataclasses import dataclass, field, fields
from pathlib import Path
from typing import List, Optional


REPORT_FILENAME = "processing_report.tsv"

COLUMNS = [
    "original_filename",
    "output_filename",
    "status",
    "original_size_kb",
    "output_size_kb",
    "reduction_pct",
    "original_dimensions",
    "output_dimensions",
    "metadata_action",
    "gps_written",
    "warnings",
]


@dataclass
class ReportRow:
    """Holds data for one row of the processing report."""

    original_filename: str = ""
    output_filename: str = ""
    status: str = "success"          # success | skipped | error
    original_size_kb: float = 0.0
    output_size_kb: float = 0.0
    reduction_pct: float = 0.0
    original_dimensions: str = ""    # e.g. "3024x4032"
    output_dimensions: str = ""      # e.g. "1536x2048"
    metadata_action: str = ""        # stripped_gps | stripped_all | preserved
    gps_written: bool = False
    warnings: str = ""               # semicolon-separated warning messages

    def add_warning(self, msg: str) -> None:
        """Append a warning message."""
        if self.warnings:
            self.warnings += "; " + msg
        else:
            self.warnings = msg


def write_report(output_dir: Path, rows: List[ReportRow]) -> Path:
    """
    Write processing_report.tsv into output_dir.

    Returns the path to the written file.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / REPORT_FILENAME

    with open(report_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS, delimiter="	")
        writer.writeheader()
        for row in rows:
            writer.writerow({
                "original_filename": row.original_filename,
                "output_filename": row.output_filename,
                "status": row.status,
                "original_size_kb": f"{row.original_size_kb:.1f}",
                "output_size_kb": f"{row.output_size_kb:.1f}",
                "reduction_pct": f"{row.reduction_pct:.1f}",
                "original_dimensions": row.original_dimensions,
                "output_dimensions": row.output_dimensions,
                "metadata_action": row.metadata_action,
                "gps_written": "yes" if row.gps_written else "no",
                "warnings": row.warnings,
            })

    return report_path
