# imgseo — Claude Code Instructions

## Project Overview

Cross-platform Python CLI tool for image SEO optimization. Resizes, compresses, renames, and embeds SEO metadata (IPTC/XMP/EXIF) into images — without stripping existing useful metadata. This is the core gap in tools like TinyPNG and Squoosh.

Target users: web developers, SEO professionals, digital agencies.
Distribution: PyPI (`pip install imgseo`) + GitHub.

---

## Initialize This Project

When asked to initialize, create the following structure:

```bash
mkdir -p imgseo templates tests
touch imgseo/__init__.py
touch imgseo/cli.py
touch imgseo/setup_wizard.py
touch imgseo/processor.py
touch imgseo/metadata.py
touch imgseo/csv_handler.py
touch imgseo/renamer.py
touch imgseo/preflight.py
touch imgseo/reporter.py
touch templates/sample_batch.xlsx
touch tests/__init__.py
touch tests/test_processor.py
touch requirements.txt
touch pyproject.toml
touch README.md
touch .gitignore
touch .env
```

Populate `.gitignore` with:
```
.env
__pycache__/
*.pyc
*.pyo
*.egg-info/
dist/
build/
.DS_Store
optimized/
*.log
```

Populate `requirements.txt` with:
```
Pillow>=10.0.0
click>=8.0.0
```

Populate `pyproject.toml` with:
```toml
[build-system]
requires = ["setuptools>=68", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "imgseo"
version = "1.0.0"
description = "Image SEO optimizer — resize, compress, and embed metadata without stripping it"
readme = "README.md"
requires-python = ">=3.9"
dependencies = [
    "Pillow>=10.0.0",
    "click>=8.0.0",
]

[tool.setuptools.packages.find]
where = ["."]
include = ["imgseo*"]

[project.scripts]
imgseo = "imgseo.cli:main"
```

Generate `templates/sample_batch.xlsx` from the file bundled in the repo. It contains a **Batch** sheet (header + 2 example rows) and an **Instructions** sheet.

---

## Architecture

### Hard decisions — do not change these

- **ExifTool via subprocess only** — do not use piexif, iptcinfo3, or python-xmp-toolkit. They have gaps with IPTC+XMP combined. Shell out to ExifTool for all metadata read/write/strip.
- **Pillow only for image processing** — resize, crop, JPEG conversion. No ImageMagick dependency.
- **Always output JPEG** — no WebP, no AVIF in Phase 1.
- **No face detection** — crop modes are: none, center, top, bottom, left, right. No OpenCV.
- **No AI-generated metadata** — GPS coordinates must come from the Excel file or be left blank.
- **Excel (.xlsx) input** — batch files are Excel workbooks (openpyxl). Keywords contain commas which break CSV/TSV parsing. The Batch sheet is the active sheet; an Instructions sheet documents columns. No TSV input in Phase 1.

### Module responsibilities

| File | Responsibility |
|---|---|
| `cli.py` | Entry point. Routes `run`, `single`, `check` commands via Click. |
| `setup_wizard.py` | Interactive project setup. Saves/loads `project.json` in output folder. |
| `processor.py` | Pillow: auto-orient, crop, resize, save JPEG. |
| `metadata.py` | ExifTool subprocess wrapper: read existing metadata, strip, write SEO fields. |
| `csv_handler.py` | Read Excel (.xlsx) via openpyxl (first/active sheet), validate required columns, normalize rows, merge with project defaults. |
| `renamer.py` | Slugify titles, auto-number duplicate output_name values. |
| `preflight.py` | Check ExifTool is installed. Print OS-specific install instructions if missing. |
| `reporter.py` | Write `processing_report.tsv` (tab-delimited, internal report) to output folder after batch run. |

---

## Commands

```bash
imgseo run --input ./photos --excel batch.xlsx        # batch mode
imgseo single --input photo.jpg                      # single image, interactive
imgseo check                                         # verify ExifTool installed
```

### Key flags for `imgseo run`

| Flag | Default | Description |
|---|---|---|
| `--input` | required | folder containing source images |
| `--excel` | required | path to metadata Excel (.xlsx) file |
| `--output` | `./optimized` | output folder |
| `--project` | auto-detected | path to saved project.json |
| `--dry-run` | off | preview output, no files written |
| `--quality` | 88 | JPEG quality override |
| `--max-dimension` | 2048 | max width or height in px |
| `--strip` | from project.json | `gps` / `all` / `none` |
| `--crop` | from project.json | `none` / `center` / `top` / `bottom` / `left` / `right` |
| `--no-rename` | off | skip SEO rename, keep original filename |
| `--no-report` | off | skip writing processing_report.tsv |

---

## Excel Schema

**Format:** Excel workbook (.xlsx). Open `templates/sample_batch.xlsx` as your starting point. Edit the **Batch** sheet; the **Instructions** sheet documents every column.

Required columns: `filename`, `title`, `description`, `keywords`

Optional columns: `output_name`, `gps_lat`, `gps_long`, `copyright`, `creator`, `website_url`, `strip_metadata`, `crop`

`strip_metadata` values: `gps` / `all` / `none` — per-row override of project default.

Keywords are comma-separated within a single cell — e.g. `ceramic coating miami, car detailing, paint protection`

---

## Key Behaviours

### project.json
Saved to output folder on first run. Loaded automatically on subsequent runs from same folder.

```json
{
  "business_name": "Arhont Detail",
  "website_url": "https://arhont.rs",
  "copyright": "© 2025 Arhont Detail",
  "creator": "Arhont Detail",
  "strip_metadata": "gps",
  "max_dimension": 2048,
  "quality": 88,
  "crop": "none"
}
```

### output_name numbering
Same `output_name` across multiple rows → auto-append counter:
`ceramic-coating-miami` → `ceramic-coating-miami-1.jpg`, `-2.jpg`, `-3.jpg`

If `output_name` blank → slugify from `title`, then apply same counter logic.

### GPS reference logic
- `gps_lat < 0` → `GPSLatitudeRef=S`, strip minus
- `gps_long < 0` → `GPSLongitudeRef=W`, strip minus
- Both blank → skip GPS fields entirely

### date_created logic
- Original image has `EXIF:DateTimeOriginal` → keep it
- Otherwise → write today's date (`YYYY:MM:DD HH:MM:SS`)
- No TSV column — fully automatic

### Auto-orient
Always run `ImageOps.exif_transpose(image)` before any processing. Fixes phone portrait/landscape rotation.

### Resize
Only downscale, never upscale:
```python
if max(width, height) > max_dimension:
    image.thumbnail((max_dimension, max_dimension), Image.LANCZOS)
```

### ExifTool command pattern

Strip GPS only, write SEO fields:
```bash
exiftool -overwrite_original \
  -gps:all= \
  -IPTC:ObjectName="$title" \
  -XMP:Title="$title" \
  -XMP:Description="$description" \
  -IPTC:Caption-Abstract="$description" \
  -IPTC:Keywords="$keywords" \
  -XMP:Subject="$keywords" \
  -IPTC:CopyrightNotice="$copyright" \
  -XMP:Rights="$copyright" \
  -IPTC:By-line="$creator" \
  -XMP:Creator="$creator" \
  -XMP:WebStatement="$website_url" \
  -XMP:DateCreated="$date" \
  -GPSLatitude="$lat" -GPSLatitudeRef="$lat_ref" \
  -GPSLongitude="$long" -GPSLongitudeRef="$long_ref" \
  -charset UTF8 -charset iptc=UTF8 \
  "$output_file"
```

Strip ALL metadata, then write SEO fields — same as above but replace `-gps:all=` with `-all=`.

---

## processing_report.tsv columns

```
original_filename, output_filename, status, original_size_kb,
output_size_kb, reduction_pct, original_dimensions,
output_dimensions, metadata_action, gps_written, warnings
```

`status`: `success` / `skipped` / `error`
`metadata_action`: `stripped_gps` / `stripped_all` / `preserved`

---

## Coding Conventions

- Python 3.9+ compatible — no 3.10+ match statements
- Type hints on all function signatures
- Docstrings on all public functions (one line is fine)
- No bare `except:` — always catch specific exceptions
- All user-facing strings go through `click.echo()`, not `print()`
- Errors that should stop processing: raise exceptions, let `cli.py` catch and display cleanly
- Warnings that should continue processing: collect in a list, include in report
- Never hardcode paths — always use `pathlib.Path`
- Test files go in `tests/` — use `pytest`

---

## Known Windows Quirks

- Use `python` not `python3` on Windows
- Backslashes in strings must be properly escaped — use `pathlib.Path` everywhere to avoid manual path construction
- `pip install -e .` requires the `[tool.setuptools.packages.find]` section in pyproject.toml or setuptools will refuse to build (multiple top-level packages discovered error)
- Chocolatey installs require admin PowerShell (`Run as administrator`)
- After adding to PATH, VSCode must be fully restarted to pick up the change

---

## Phase 1 Scope — Do Not Add

- WebP / AVIF output
- Face detection (OpenCV)
- AI-generated metadata or GPS coordinates
- GUI or web interface
- Structured data / JSON-LD
- Alt text generation (HTML-level, not file-level)
- Cloud storage integration

---

## Implementation Order

Build and test in this sequence — each module depends on the ones before it:

1. `preflight.py` — standalone, no deps
2. `processor.py` — Pillow only, testable with any image
3. `renamer.py` — pure string logic, easy to unit test
4. `metadata.py` — ExifTool wrapper, test with a real JPEG
5. `csv_handler.py` — reads Excel (.xlsx) via openpyxl, validates, normalizes
6. `setup_wizard.py` — interactive prompts + project.json
7. `reporter.py` — dict → TSV (internal processing report)
8. `cli.py` — wires everything together
9. `pyproject.toml` — finalize entry point
10. `README.md` — write last, reflects actual behaviour
