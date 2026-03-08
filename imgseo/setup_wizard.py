"""Interactive project setup and project.json persistence."""

import json
from pathlib import Path
from typing import Dict, Any, Optional

import click

PROJECT_FILENAME = "project.json"

DEFAULTS: Dict[str, Any] = {
    "business_name": "",
    "website_url": "",
    "copyright": "",
    "creator": "",
    "strip_metadata": "gps",
    "max_dimension": 2048,
    "quality": 88,
    "crop": "none",
}


def load_project(output_dir: Path) -> Optional[Dict[str, Any]]:
    """Load project.json from output_dir, or return None if it doesn't exist."""
    project_file = output_dir / PROJECT_FILENAME
    if not project_file.exists():
        return None
    with open(project_file, encoding="utf-8") as fh:
        return json.load(fh)


def save_project(output_dir: Path, project: Dict[str, Any]) -> None:
    """Save project settings to project.json in output_dir."""
    output_dir.mkdir(parents=True, exist_ok=True)
    project_file = output_dir / PROJECT_FILENAME
    with open(project_file, "w", encoding="utf-8") as fh:
        json.dump(project, fh, indent=2, ensure_ascii=False)
    click.echo(f"Project settings saved to {project_file}")


def run_wizard(output_dir: Path, existing: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Run an interactive prompt to collect project-level settings.

    Pre-fills prompts from existing project if provided.
    Returns the completed project dict.
    """
    prev = existing or DEFAULTS
    click.echo("\n--- imgseo Project Setup ---")
    click.echo("Press Enter to keep existing values.\n")

    project: Dict[str, Any] = {}

    project["business_name"] = click.prompt(
        "Business name  (stored in project.json for reference)",
        default=prev.get("business_name", "")
    )
    project["website_url"] = click.prompt(
        "Website URL  (written to XMP:WebStatement on every image)",
        default=prev.get("website_url", "")
    )
    project["copyright"] = click.prompt(
        "Copyright notice  (e.g. © 2025 Acme) — written to IPTC:CopyrightNotice + XMP:Rights",
        default=prev.get("copyright", ""),
    )
    project["creator"] = click.prompt(
        "Creator / photographer name  (written to IPTC:By-line + XMP:Creator)",
        default=prev.get("creator", "")
    )
    project["strip_metadata"] = click.prompt(
        "Strip metadata by default  (none=keep all, gps=remove GPS only, all=strip everything before writing SEO fields)",
        default=prev.get("strip_metadata", "gps"),
        type=click.Choice(["none", "gps", "all"]),
    )
    project["max_dimension"] = click.prompt(
        "Max image dimension in px  (longest side â images are never upscaled)",
        default=prev.get("max_dimension", 2048), type=int
    )
    project["quality"] = click.prompt(
        "JPEG quality 1â95  (88 is a good balance; lower = smaller file, higher = better detail)",
        default=prev.get("quality", 88), type=int
    )
    project["crop"] = click.prompt(
        "Default crop mode  (anchor point used when squaring or ratio-cropping images)",
        default=prev.get("crop", "none"),
        type=click.Choice(["none", "center", "top", "bottom", "left", "right"]),
    )

    return project


def get_or_create_project(output_dir: Path, interactive: bool = True) -> Dict[str, Any]:
    """
    Load existing project.json or run the setup wizard to create one.

    If interactive is False and no project exists, returns DEFAULTS.
    """
    existing = load_project(output_dir)
    if existing:
        return existing
    if not interactive:
        return dict(DEFAULTS)
    project = run_wizard(output_dir)
    save_project(output_dir, project)
    return project
