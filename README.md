# imgseo

**Image SEO optimizer for web developers and digital marketers.**

Resize, compress, rename, and embed SEO metadata into images — without stripping it.

Most image optimization tools (TinyPNG, Squoosh, Imagify) delete all metadata on compression. For local service businesses, that metadata — title, description, keywords, GPS coordinates, copyright — is what helps Google rank images faster. This tool preserves or selectively strips metadata, then writes clean SEO fields back before the image goes live.

---

## The problem

Your client sends 40 phone photos. You need to:

- Resize them for web (phones shoot at 12MP+)
- Fix portrait/landscape orientation
- Rename them from `IMG_4821.jpg` to `ceramic-coating-miami-1.jpg`
- Embed title, description, keywords, GPS, copyright
- Strip GPS from client photos (privacy), strip everything from stock images

Doing this manually takes hours. TinyPNG does the compression but deletes everything useful. This tool does all of it in one command.

---

## Requirements

- Python 3.9+
- [ExifTool](https://exiftool.org) (handles all metadata read/write)

### Install ExifTool

```bash
# Mac
brew install exiftool

# Windows (run PowerShell as Administrator)
choco install exiftool

# Linux
sudo apt install libimage-exiftool-perl
```

### Install imgseo

```bash
pip install imgseo
```

Verify everything is working:

```bash
imgseo check
```

---

## Quick start

**1. Copy the Excel template**

Grab `templates/sample_batch.xlsx` from this repo. Open it in Excel or Google Sheets.

**2. Fill in your image data**

One row per image. Required columns: `filename`, `title`, `description`, `keywords`.

**3. Drop images + Excel into a folder**

```
project-folder/
├── IMG_4821.jpg
├── IMG_4822.jpg
├── stock-photo.jpg
└── batch.xlsx
```

**4. Run**

```bash
imgseo run --input ./project-folder --excel ./project-folder/batch.xlsx
```

First run asks for project defaults (business name, copyright, etc.) and saves them to `project.json`. Subsequent runs skip the wizard.

**5. Get your optimized images**

```
project-folder/
└── optimized/
    ├── ceramic-coating-miami-1.jpg
    ├── ceramic-coating-miami-2.jpg
    ├── boat-detailing-fort-lauderdale-1.jpg
    ├── project.json
    └── processing_report.tsv
```

---

## Excel template columns

| Column | Required | Example | Notes |
|---|---|---|---|
| `filename` | ✅ | `IMG_4821.jpg` | Original filename, any extension |
| `title` | ✅ | `Ceramic Coating in Miami` | Written to XMP:Title + IPTC:ObjectName |
| `description` | ✅ | `Professional ceramic coating...` | Max 160 chars recommended |
| `keywords` | ✅ | `ceramic coating, miami, car detailing` | Comma-separated |
| `output_name` | ❌ | `ceramic-coating-miami` | If blank, slugified from title |
| `gps_lat` | ❌ | `25.7617` | Decimal format. Blank = skip GPS |
| `gps_long` | ❌ | `-80.1918` | Negative = West/South |
| `copyright` | ❌ | `© 2025 Acme Detail` | Falls back to project default |
| `creator` | ❌ | `Acme Detail` | Photographer or agency name |
| `website_url` | ❌ | `https://acmedetail.com` | Written to XMP:WebStatement |
| `strip_metadata` | ❌ | `gps` / `all` / `none` | Per-image override of project default |
| `crop` | ❌ | `center` | Per-image override of project default |

**Tips:**
- Leave optional columns blank to use project defaults
- `strip_metadata=gps` for client photos (keeps camera EXIF, removes location)
- `strip_metadata=all` for stock or AI-generated images (removes everything, writes fresh SEO fields)
- Same `output_name` across multiple rows → auto-numbered: `service-1.jpg`, `service-2.jpg`

---

## Commands

### `imgseo run` — batch mode

```bash
imgseo run --input ./photos --excel batch.xlsx
imgseo run --input ./photos --excel batch.xlsx --output ./out
imgseo run --input ./photos --excel batch.xlsx --dry-run
```

| Flag | Default | Description |
|---|---|---|
| `--input` | required | Folder containing source images |
| `--excel` | required | Path to `.xlsx` batch file |
| `--output` | `./optimized` | Output folder |
| `--project` | auto-detected | Path to `project.json` |
| `--dry-run` | off | Preview without writing files |
| `--quality` | 88 | JPEG quality (1-95) |
| `--max-dimension` | 2048 | Max width or height in px |
| `--strip` | from project | `gps` / `all` / `none` |
| `--crop` | from project | `none` / `center` / `top` / `bottom` / `left` / `right` |
| `--no-rename` | off | Keep original filenames |
| `--no-report` | off | Skip processing report |

### `imgseo single` — one image, interactive

```bash
imgseo single --input photo.jpg
imgseo single --input photo.jpg --output ./out
```

Prompts for all metadata fields. Loads `project.json` defaults if present.

### `imgseo check` — verify dependencies

```bash
imgseo check
```

---

## What gets written to each image

| Metadata field | Standard | SEO purpose |
|---|---|---|
| Title | XMP + IPTC | Primary image name read by Google |
| Description | XMP + IPTC | Context for image content |
| Keywords | XMP + IPTC | Keyword association |
| GPS coordinates | EXIF | Local SEO — ties image to a place |
| Copyright | XMP + IPTC | Ownership signal |
| Creator / Author | XMP + IPTC | E-E-A-T signal |
| Website URL | XMP | Links image back to origin domain |
| Date Created | XMP + EXIF | Freshness signal (preserved from original if present) |

---

## Metadata strip modes

| Mode | What it does | Use for |
|---|---|---|
| `gps` | Removes GPS only, keeps all camera EXIF | Client photos |
| `all` | Strips everything, writes only SEO fields | Stock or AI-generated images |
| `none` | Keeps all existing metadata, adds SEO fields | When you want to preserve everything |

---

## project.json

Saved to your output folder on first run. Edit it directly or delete it to re-run the setup wizard.

```json
{
  "business_name": "HM Car and Boat Detailing",
  "website_url": "https://hmcarandboatdetailing.com",
  "copyright": "© 2026 HM Car and Boat Detailing",
  "creator": "HM Car and Boat Detailing",
  "strip_metadata": "gps",
  "max_dimension": 2048,
  "quality": 88,
  "crop": "none"
}
```

---

## Typical agency workflow

```
Marketer                          Web Dev
──────────────────────────────────────────────────
Gets images from client
Decides image → page mapping
Fills sample_batch.xlsx
Drops images + Excel into
shared folder (Drive/Dropbox)
Notifies web dev            →  imgseo run --input ./folder --excel batch.xlsx
                               Gets /optimized/ folder
                               Uploads to CMS
```

---

## Why not TinyPNG / Squoosh / Imagify?

Those tools are great at compression. They are not SEO tools. They strip all metadata on output — title, keywords, GPS, copyright — because they don't know what your images are for.

This tool is specifically for images going onto service pages, location pages, and portfolio pages where metadata helps Google understand what the image depicts and where it was taken.

Use both: run imgseo first, then run the output through your CDN or compression pipeline if needed. The origin JPEG retains its metadata even when a CDN serves WebP or AVIF derivatives.

---

## Installation for development

```bash
git clone https://github.com/yourusername/imgseo.git
cd imgseo
pip install -e .
pip install -r requirements.txt
imgseo check
```

---

## Dependencies

- [Pillow](https://python-pillow.org/) — image resizing, cropping, JPEG conversion
- [click](https://click.palletsprojects.com/) — CLI interface
- [openpyxl](https://openpyxl.readthedocs.io/) — Excel file reading
- [ExifTool](https://exiftool.org) — metadata read/write/strip (external, not a Python package)

---

## Roadmap

- [x] Batch processing via Excel
- [x] Single image interactive mode
- [x] GPS stripping / full metadata strip
- [x] SEO-friendly rename with auto-numbering
- [x] processing_report.tsv output
- [ ] Desktop app (Windows/Mac) — no terminal required
- [ ] Web service — upload images, download optimized zip

---

## Author

Built by [Elenion Digital](https://elenion.digital/) — a digital transformation agency working with small businesses across the US.

---

## License

MIT
