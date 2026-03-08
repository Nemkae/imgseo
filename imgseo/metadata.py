"""ExifTool subprocess wrapper for reading, stripping, and writing SEO metadata."""

import os
import subprocess
import json
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any


def _run_exiftool(args: list) -> subprocess.CompletedProcess:
    """Run exiftool with the given arguments and return the result.

    On Windows, arguments are passed via a UTF-8 BOM argfile to avoid
    codepage mangling of non-ASCII characters (e.g. © in copyright fields).
    """
    try:
        if os.name == "nt":
            # Write args to a temp file with UTF-8 BOM so ExifTool reads
            # them as UTF-8 regardless of the system codepage.
            with tempfile.NamedTemporaryFile(
                mode="wb", suffix=".args", delete=False
            ) as fh:
                argfile = fh.name
                fh.write(b"\xef\xbb\xbf")  # UTF-8 BOM
                for arg in args:
                    fh.write((arg + "\n").encode("utf-8"))
            try:
                result = subprocess.run(
                    ["exiftool", "-@", argfile],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=60,
                )
            finally:
                os.unlink(argfile)
        else:
            result = subprocess.run(
                ["exiftool"] + args,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=60,
            )
        return result
    except FileNotFoundError as exc:
        raise RuntimeError("ExifTool not found. Run 'imgseo check' for install instructions.") from exc
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("ExifTool timed out processing the file.") from exc


def read_metadata(image_path: Path) -> Dict[str, Any]:
    """Read all metadata from an image and return as a dict."""
    result = _run_exiftool(["-json", "-charset", "UTF8", str(image_path)])
    if result.returncode != 0:
        raise RuntimeError(f"ExifTool error reading metadata: {result.stderr.strip()}")
    data = json.loads(result.stdout)
    return data[0] if data else {}


def get_date_created(image_path: Path) -> str:
    """
    Return the DateTimeOriginal from the image, or today's date if absent.

    Format: YYYY:MM:DD HH:MM:SS
    """
    metadata = read_metadata(image_path)
    existing = metadata.get("DateTimeOriginal") or metadata.get("CreateDate")
    if existing:
        return existing
    return datetime.now().strftime("%Y:%m:%d %H:%M:%S")


def _gps_args(gps_lat: Optional[str], gps_long: Optional[str]) -> list:
    """Build ExifTool GPS arguments from raw lat/long strings."""
    args = []
    lat_str = (gps_lat or "").strip()
    long_str = (gps_long or "").strip()

    if not lat_str or not long_str:
        return args

    try:
        lat = float(lat_str)
        lon = float(long_str)
    except ValueError:
        return args

    lat_ref = "S" if lat < 0 else "N"
    lon_ref = "W" if lon < 0 else "E"
    lat_abs = abs(lat)
    lon_abs = abs(lon)

    args += [
        f"-GPSLatitude={lat_abs}",
        f"-GPSLatitudeRef={lat_ref}",
        f"-GPSLongitude={lon_abs}",
        f"-GPSLongitudeRef={lon_ref}",
    ]
    return args


def write_seo_metadata(
    image_path: Path,
    title: str,
    description: str,
    keywords: str,
    copyright: str = "",
    creator: str = "",
    website_url: str = "",
    gps_lat: Optional[str] = None,
    gps_long: Optional[str] = None,
    strip_mode: str = "none",
    date_created: Optional[str] = None,
) -> bool:
    """
    Strip and/or write SEO metadata to an image using ExifTool.

    strip_mode: 'none' | 'gps' | 'all'
    Returns True on success, raises RuntimeError on failure.
    """
    if date_created is None:
        date_created = get_date_created(image_path)

    args = ["-overwrite_original", "-charset", "UTF8", "-charset", "iptc=UTF8"]

    # Strip logic
    if strip_mode == "all":
        args.append("-all=")
    elif strip_mode == "gps":
        args.append("-gps:all=")

    # Core SEO fields
    args += [
        f"-IPTC:ObjectName={title}",
        f"-XMP:Title={title}",
        f"-XMP:Description={description}",
        f"-IPTC:Caption-Abstract={description}",
        f"-IPTC:Keywords={keywords}",
        f"-XMP:Subject={keywords}",
        f"-XMP:DateCreated={date_created}",
    ]

    if copyright:
        args += [
            f"-IPTC:CopyrightNotice={copyright}",
            f"-XMP:Rights={copyright}",
        ]
    if creator:
        args += [
            f"-IPTC:By-line={creator}",
            f"-XMP:Creator={creator}",
        ]
    if website_url:
        args.append(f"-XMP:WebStatement={website_url}")

    # GPS
    args += _gps_args(gps_lat, gps_long)

    args.append(str(image_path))

    result = _run_exiftool(args)
    if result.returncode != 0:
        raise RuntimeError(f"ExifTool error writing metadata: {result.stderr.strip()}")
    return True
