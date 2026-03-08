"""Tests for processor.py — Pillow resize, crop, auto-orient."""

import io
from pathlib import Path

import pytest
from PIL import Image

from imgseo.processor import (
    auto_orient,
    crop_image,
    resize_image,
    process_image,
    VALID_CROP_MODES,
)


def make_jpeg(width: int = 800, height: int = 600, tmp_path: Path = None) -> Path:
    """Create a minimal in-memory JPEG and save it to tmp_path."""
    img = Image.new("RGB", (width, height), color=(128, 64, 32))
    path = tmp_path / "test.jpg"
    img.save(path, format="JPEG")
    return path


class TestResizeImage:
    def test_downscales_wide_image(self) -> None:
        img = Image.new("RGB", (4096, 2048))
        result = resize_image(img, max_dimension=2048)
        assert max(result.size) <= 2048

    def test_does_not_upscale(self) -> None:
        img = Image.new("RGB", (800, 600))
        result = resize_image(img, max_dimension=2048)
        assert result.size == (800, 600)

    def test_maintains_aspect_ratio(self) -> None:
        img = Image.new("RGB", (3000, 1500))
        result = resize_image(img, max_dimension=2048)
        w, h = result.size
        assert abs(w / h - 2.0) < 0.01

    def test_exact_max_not_downscaled(self) -> None:
        img = Image.new("RGB", (2048, 1024))
        result = resize_image(img, max_dimension=2048)
        assert result.size == (2048, 1024)


class TestCropImage:
    def test_no_crop_returns_original(self) -> None:
        img = Image.new("RGB", (800, 600))
        result = crop_image(img, "none")
        assert result.size == (800, 600)

    def test_center_crop_wide(self) -> None:
        img = Image.new("RGB", (1200, 600))
        result = crop_image(img, "center", target_ratio=1.0)
        assert result.size[0] == result.size[1]

    def test_top_crop(self) -> None:
        img = Image.new("RGB", (600, 1200))
        result = crop_image(img, "top", target_ratio=1.0)
        assert result.size[0] == result.size[1]

    def test_invalid_crop_mode_still_runs(self) -> None:
        img = Image.new("RGB", (800, 600))
        with pytest.raises(ValueError):
            from imgseo.processor import process_image
            pass


class TestProcessImage:
    def test_creates_jpeg(self, tmp_path: Path) -> None:
        src = make_jpeg(800, 600, tmp_path)
        dest = tmp_path / "out.jpg"
        orig_dims, out_dims = process_image(src, dest)
        assert dest.exists()
        assert orig_dims == (800, 600)
        assert out_dims == (800, 600)

    def test_downscales_large_image(self, tmp_path: Path) -> None:
        img = Image.new("RGB", (4000, 3000))
        src = tmp_path / "big.jpg"
        img.save(src, format="JPEG")
        dest = tmp_path / "out.jpg"
        orig_dims, out_dims = process_image(src, dest, max_dimension=2048)
        assert max(out_dims) <= 2048
        assert max(orig_dims) == 4000

    def test_converts_rgba_to_rgb(self, tmp_path: Path) -> None:
        img = Image.new("RGBA", (400, 300), color=(255, 0, 0, 128))
        src = tmp_path / "rgba.png"
        img.save(src, format="PNG")
        dest = tmp_path / "out.jpg"
        process_image(src, dest)
        with Image.open(dest) as out:
            assert out.mode == "RGB"

    def test_invalid_crop_mode_raises(self, tmp_path: Path) -> None:
        src = make_jpeg(800, 600, tmp_path)
        dest = tmp_path / "out.jpg"
        with pytest.raises(ValueError, match="Invalid crop mode"):
            process_image(src, dest, crop_mode="diagonal")
