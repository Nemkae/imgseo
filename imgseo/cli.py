"""Entry point. Routes run, single, template, check commands via Click."""

from pathlib import Path
from typing import Optional

import click

from imgseo import preflight, processor, metadata, csv_handler, renamer, setup_wizard, reporter


@click.group()
def main() -> None:
    """imgseo -- Image SEO optimizer."""
    pass


@main.command()
def check() -> None:
    """Verify ExifTool is installed and show its version."""
    if preflight.check_exiftool():
        version = preflight.get_exiftool_version()
        click.echo(f"ExifTool found: version {version}")
    else:
        click.echo(preflight.get_install_instructions(), err=True)
        raise SystemExit(1)



@main.command()
@click.option("--input", "input_dir", required=True,
              type=click.Path(exists=True, file_okay=False),
              help="Directory containing source images.")
@click.option("--excel", "excel_path", required=True,
              type=click.Path(exists=True, dir_okay=False), help="Batch Excel (.xlsx) file.")
@click.option("--output", "output_dir", default="./optimized", show_default=True,
              help="Output directory.")
@click.option("--project", "project_path", default=None, help="Path to project.json.")
@click.option("--dry-run", is_flag=True, default=False,
              help="Preview without writing files.")
@click.option("--quality", default=None, type=int, help="JPEG quality (1-95).")
@click.option("--max-dimension", default=None, type=int, help="Max image dimension in px.")
@click.option("--strip", default=None,
              type=click.Choice(["none", "gps", "all"]), help="Metadata strip mode.")
@click.option("--crop", default=None,
              type=click.Choice(["none", "center", "top", "bottom", "left", "right"]),
              help="Crop mode.")
@click.option("--no-rename", is_flag=True, default=False, help="Keep original filenames.")
@click.option("--no-report", is_flag=True, default=False,
              help="Skip writing processing_report.tsv.")
def run(
    input_dir: str,
    excel_path: str,
    output_dir: str,
    project_path: Optional[str],
    dry_run: bool,
    quality: Optional[int],
    max_dimension: Optional[int],
    strip: Optional[str],
    crop: Optional[str],
    no_rename: bool,
    no_report: bool,
) -> None:
    """Process a batch of images using an Excel file."""
    preflight.require_exiftool()

    input_path = Path(input_dir)
    output_path = Path(output_dir)

    proj_dir = Path(project_path).parent if project_path else output_path
    project = setup_wizard.get_or_create_project(proj_dir, interactive=True)

    if quality is not None:
        project["quality"] = quality
    if max_dimension is not None:
        project["max_dimension"] = max_dimension
    if strip is not None:
        project["strip_metadata"] = strip
    if crop is not None:
        project["crop"] = crop

    rows = csv_handler.load_excel(Path(excel_path))
    rows = csv_handler.merge_with_project(rows, project)

    if no_rename:
        output_stems = [Path(r["filename"]).stem for r in rows]
    else:
        output_stems = renamer.resolve_output_names(rows)

    report_rows: list = []
    success = skipped = errors = 0

    for row, stem in zip(rows, output_stems):
        fname = row["filename"]
        report_row = reporter.ReportRow(original_filename=fname)
        src_file = input_path / fname

        if not src_file.exists():
            click.echo(f"  [SKIP] {fname} -- file not found", err=True)
            report_row.status = "skipped"
            report_row.add_warning("Source file not found")
            report_rows.append(report_row)
            skipped += 1
            continue

        dest_file = output_path / f"{stem}.jpg"
        report_row.output_filename = dest_file.name
        report_row.original_size_kb = src_file.stat().st_size / 1024

        if dry_run:
            click.echo(f"  [DRY] {fname} -> {dest_file.name}")
            report_row.status = "skipped"
            report_row.add_warning("dry-run")
            report_rows.append(report_row)
            skipped += 1
            continue

        try:
            orig_dims, out_dims = processor.process_image(
                input_path=src_file,
                output_path=dest_file,
                max_dimension=project["max_dimension"],
                quality=project["quality"],
                crop_mode=row.get("crop", "none"),
            )
            report_row.original_dimensions = f"{orig_dims[0]}x{orig_dims[1]}"
            report_row.output_dimensions = f"{out_dims[0]}x{out_dims[1]}"
            report_row.output_size_kb = dest_file.stat().st_size / 1024
            if report_row.original_size_kb > 0:
                report_row.reduction_pct = (
                    1 - report_row.output_size_kb / report_row.original_size_kb
                ) * 100

            strip_mode = row.get("strip_metadata", "none")
            gps_lat = row.get("gps_lat") or None
            gps_long = row.get("gps_long") or None

            metadata.write_seo_metadata(
                image_path=dest_file,
                title=row["title"],
                description=row["description"],
                keywords=row["keywords"],
                copyright=row.get("copyright", ""),
                creator=row.get("creator", ""),
                website_url=row.get("website_url", ""),
                gps_lat=gps_lat,
                gps_long=gps_long,
                strip_mode=strip_mode,
            )

            if strip_mode == "gps":
                report_row.metadata_action = "stripped_gps"
            elif strip_mode == "all":
                report_row.metadata_action = "stripped_all"
            else:
                report_row.metadata_action = "preserved"

            report_row.gps_written = bool(gps_lat and gps_long)
            report_row.status = "success"
            click.echo(f"  [OK]  {fname} -> {dest_file.name}")
            success += 1

        except Exception as exc:
            click.echo(f"  [ERR] {fname}: {exc}", err=True)
            report_row.status = "error"
            report_row.add_warning(str(exc))
            errors += 1

        report_rows.append(report_row)

    click.echo(f"Done: {success} success, {skipped} skipped, {errors} errors.")

    if not no_report and not dry_run:
        report_path = reporter.write_report(output_path, report_rows)
        click.echo(f"Report: {report_path}")


@main.command()
@click.option("--input", "input_file", required=True,
              type=click.Path(exists=True, dir_okay=False), help="Source image file.")
@click.option("--output", "output_dir", default="./optimized", show_default=True,
              help="Output directory.")
@click.option("--quality", default=88, show_default=True, type=int, help="JPEG quality.")
@click.option("--max-dimension", default=2048, show_default=True, type=int,
              help="Max dimension in px.")
def single(input_file: str, output_dir: str, quality: int, max_dimension: int) -> None:
    """Process a single image interactively."""
    preflight.require_exiftool()

    src = Path(input_file)
    output_path = Path(output_dir)

    click.echo(f"Processing: {src.name}")

    title = click.prompt("Title")
    description = click.prompt("Description")
    keywords = click.prompt("Keywords (comma-separated)")
    copyright_str = click.prompt("Copyright", default="")
    creator = click.prompt("Creator", default="")
    website_url = click.prompt("Website URL", default="")
    gps_lat = click.prompt("GPS Latitude (blank to skip)", default="") or None
    gps_long = click.prompt("GPS Longitude (blank to skip)", default="") or None
    strip_mode = click.prompt(
        "Strip metadata",
        default="gps",
        type=click.Choice(["none", "gps", "all"]),
    )
    output_name = click.prompt("Output name (blank = slugify from title)", default="")
    stem = renamer.slugify(output_name) if output_name else renamer.slugify(title)
    dest = output_path / f"{stem}.jpg"

    orig_dims, out_dims = processor.process_image(
        input_path=src,
        output_path=dest,
        max_dimension=max_dimension,
        quality=quality,
    )

    metadata.write_seo_metadata(
        image_path=dest,
        title=title,
        description=description,
        keywords=keywords,
        copyright=copyright_str,
        creator=creator,
        website_url=website_url,
        gps_lat=gps_lat,
        gps_long=gps_long,
        strip_mode=strip_mode,
    )

    size_in = src.stat().st_size / 1024
    size_out = dest.stat().st_size / 1024
    reduction = (1 - size_out / size_in) * 100 if size_in else 0

    click.echo(f"Saved: {dest}")
    click.echo(f"  {orig_dims[0]}x{orig_dims[1]} -> {out_dims[0]}x{out_dims[1]}")
    click.echo(f"  {size_in:.1f} KB -> {size_out:.1f} KB ({reduction:.1f}% reduction)")
