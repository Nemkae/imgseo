"""Image processing: auto-orient, crop, resize, and save as JPEG using Pillow."""

from pathlib import Path
from typing import Tuple, Optional

from PIL import Image, ImageOps

VALID_CROP_MODES = {"none", "center", "top", "bottom", "left", "right"}


def auto_orient(image: Image.Image) -> Image.Image:
    """Apply EXIF-based rotation so the image displays correctly."""
    return ImageOps.exif_transpose(image)


def crop_image(image: Image.Image, mode: str, target_ratio: Optional[float] = None) -> Image.Image:
    """
    Crop the image to a given aspect ratio using the specified anchor.

    If target_ratio is None, returns the image unchanged.
    mode must be one of: none, center, top, bottom, left, right.
    """
    if mode == "none" or target_ratio is None:
        return image

    width, height = image.size
    current_ratio = width / height

    if abs(current_ratio - target_ratio) < 0.01:
        return image

    if current_ratio > target_ratio:
        # Too wide — crop sides
        new_width = int(height * target_ratio)
        if mode in ("center", "top", "bottom"):
            left = (width - new_width) // 2
        elif mode == "left":
            left = 0
        else:  # right
            left = width - new_width
        return image.crop((left, 0, left + new_width, height))
    else:
        # Too tall — crop top/bottom
        new_height = int(width / target_ratio)
        if mode in ("center", "left", "right"):
            top = (height - new_height) // 2
        elif mode == "top":
            top = 0
        else:  # bottom
            top = height - new_height
        return image.crop((0, top, width, top + new_height))


def resize_image(image: Image.Image, max_dimension: int) -> Image.Image:
    """Downscale image so its longest side fits within max_dimension. Never upscales."""
    width, height = image.size
    if max(width, height) > max_dimension:
        image.thumbnail((max_dimension, max_dimension), Image.LANCZOS)
    return image


def process_image(
    input_path: Path,
    output_path: Path,
    max_dimension: int = 2048,
    quality: int = 88,
    crop_mode: str = "none",
    target_ratio: Optional[float] = None,
) -> Tuple[Tuple[int, int], Tuple[int, int]]:
    """
    Load, orient, crop, resize, and save an image as JPEG.

    Returns (original_dimensions, output_dimensions).
    Raises OSError if the file cannot be opened or saved.
    """
    if crop_mode not in VALID_CROP_MODES:
        raise ValueError(f"Invalid crop mode '{crop_mode}'. Must be one of: {VALID_CROP_MODES}")

    with Image.open(input_path) as img:
        original_dimensions = img.size
        img = auto_orient(img)

        if img.mode not in ("RGB", "L"):
            img = img.convert("RGB")

        if crop_mode != "none":
            img = crop_image(img, crop_mode, target_ratio)

        img = resize_image(img, max_dimension)
        output_dimensions = img.size

        output_path.parent.mkdir(parents=True, exist_ok=True)
        img.save(output_path, format="JPEG", quality=quality, optimize=True)

    return original_dimensions, output_dimensions
