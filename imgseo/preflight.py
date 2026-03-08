"""Check that required external tools are installed."""

import shutil
import subprocess
import platform
import click


def check_exiftool() -> bool:
    """Return True if ExifTool is available on PATH."""
    return shutil.which("exiftool") is not None


def get_install_instructions() -> str:
    """Return OS-specific instructions for installing ExifTool."""
    system = platform.system()
    if system == "Windows":
        return (
            "ExifTool not found.\n"
            "Install it from: https://exiftool.org\n"
            "After downloading, extract exiftool(-k).exe, rename it to exiftool.exe,\n"
            "and place it in a directory on your PATH (e.g. C:\\Windows\\)."
        )
    elif system == "Darwin":
        return (
            "ExifTool not found.\n"
            "Install via Homebrew:  brew install exiftool\n"
            "Or download from:      https://exiftool.org"
        )
    else:
        return (
            "ExifTool not found.\n"
            "Install via your package manager:\n"
            "  Ubuntu/Debian:  sudo apt install libimage-exiftool-perl\n"
            "  Fedora/RHEL:    sudo dnf install perl-Image-ExifTool\n"
            "Or download from: https://exiftool.org"
        )


def get_exiftool_version() -> str:
    """Return the installed ExifTool version string, or empty string on failure."""
    try:
        result = subprocess.run(
            ["exiftool", "-ver"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return result.stdout.strip()
    except (subprocess.SubprocessError, FileNotFoundError):
        return ""


def require_exiftool() -> None:
    """Raise SystemExit with install instructions if ExifTool is missing."""
    if not check_exiftool():
        raise SystemExit(get_install_instructions())
