"""Image loading and preprocessing for OCR."""

from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps


_SUPPORTED_FORMATS = {
    ".png": {"PNG"},
    ".jpg": {"JPEG"},
    ".jpeg": {"JPEG"},
}


class ImageLoadError(Exception):
    """Raised when an image cannot be loaded or processed."""


def load_image_for_ocr(file_path: str | Path) -> Image.Image:
    """Load and preprocess a PNG or JPEG image for OCR.

    The source image is opened read-only. This function returns a separate,
    grayscale image with orientation corrected where EXIF data is available.
    """

    source = Path(file_path)
    allowed_formats = _SUPPORTED_FORMATS.get(source.suffix.lower())

    if allowed_formats is None:
        raise ImageLoadError(
            f"Unsupported image extension '{source.suffix}'. "
            "Supported extensions are PNG, JPG, and JPEG."
        )

    try:
        with Image.open(source) as original:
            if original.format not in allowed_formats:
                raise ImageLoadError(
                    f"File extension '{source.suffix}' does not match "
                    f"the image format '{original.format}'."
                )

            # Load pixel data while the file is open so corruption is caught here.
            original.load()

            oriented = ImageOps.exif_transpose(original)
            grayscale = ImageOps.grayscale(oriented)
            enhanced = ImageOps.autocontrast(grayscale)

            # Apply a modest contrast boost to help OCR read faded text.
            return ImageEnhance.Contrast(enhanced).enhance(1.2)

    except ImageLoadError:
        raise
    except (Image.DecompressionBombError, OSError, ValueError) as exc:
        raise ImageLoadError(
            f"Could not load image '{source.name}': {exc}"
        ) from exc