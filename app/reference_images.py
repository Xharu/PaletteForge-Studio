"""Shared raster admission checks for the backend and local Streamlit preview."""

from __future__ import annotations

import struct
from typing import Literal

from PIL import Image

MAX_REFERENCE_BYTES = 10_000_000
MAX_REFERENCE_SIDE = 8192
MAX_REFERENCE_PIXELS = 12_000_000


ImageFormat = Literal["PNG", "JPEG", "WEBP"]
ErrorCode = Literal[
    "REFERENCE_TOO_LARGE",
    "UNSUPPORTED_REFERENCE_FORMAT",
    "INVALID_REFERENCE_IMAGE",
    "INSUFFICIENT_VISIBLE_COLORS",
]


class ReferenceAnalysisError(ValueError):
    """Input failure with a stable code and a message safe to show to the user."""

    def __init__(self, code: ErrorCode, message: str) -> None:
        super().__init__(message)
        self.code = code


def _detect_format(data: bytes) -> ImageFormat:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "PNG"
    if data.startswith(b"\xff\xd8\xff"):
        return "JPEG"
    if data.startswith(b"RIFF") and data[8:12] == b"WEBP":
        return "WEBP"
    raise ReferenceAnalysisError(
        "UNSUPPORTED_REFERENCE_FORMAT", "La referencia debe ser PNG, JPEG o WebP."
    )


def _check_dimensions(size: tuple[int, int]) -> None:
    width, height = size
    if min(size) < 1:
        raise ReferenceAnalysisError("INVALID_REFERENCE_IMAGE", "Las dimensiones no son válidas.")
    if max(size) > MAX_REFERENCE_SIDE or width * height > MAX_REFERENCE_PIXELS:
        raise ReferenceAnalysisError(
            "REFERENCE_TOO_LARGE",
            "La referencia supera 8192 píxeles por lado o 12 millones de píxeles.",
        )


def _preflight_raster_header(data: bytes, image_format: ImageFormat) -> None:
    if image_format == "PNG" and len(data) >= 24 and data[12:16] == b"IHDR":
        _check_dimensions(struct.unpack_from(">II", data, 16))

    if image_format != "WEBP":
        return

    # Pillow's WebP decoder can allocate its canvas during Image.open.
    chunk = data[12:16]
    if chunk == b"VP8X" and len(data) >= 30:
        size = (int.from_bytes(data[24:27], "little") + 1, int.from_bytes(data[27:30], "little") + 1)
        _check_dimensions(size)
        if data[20] & 0x02:
            raise ReferenceAnalysisError(
                "UNSUPPORTED_REFERENCE_FORMAT", "La referencia debe tener un solo fotograma."
            )
    elif chunk == b"VP8L" and len(data) >= 25 and data[20] == 0x2F:
        bits = int.from_bytes(data[21:25], "little")
        _check_dimensions(((bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1))
    elif chunk == b"VP8 " and len(data) >= 30 and data[23:26] == b"\x9d\x01\x2a":
        width, height = struct.unpack_from("<HH", data, 26)
        _check_dimensions((width & 0x3FFF, height & 0x3FFF))
    else:
        raise ReferenceAnalysisError(
            "INVALID_REFERENCE_IMAGE", "La cabecera WebP no contiene un tamaño válido."
        )


def _validate_image_header(image: Image.Image) -> None:
    _check_dimensions(image.size)
    if getattr(image, "is_animated", False):
        raise ReferenceAnalysisError(
            "UNSUPPORTED_REFERENCE_FORMAT", "La referencia debe tener un solo fotograma."
        )


def check_raster_input(data: bytes) -> ImageFormat:
    if len(data) > MAX_REFERENCE_BYTES:
        raise ReferenceAnalysisError("REFERENCE_TOO_LARGE", "La referencia supera 10 MB.")
    if not data:
        raise ReferenceAnalysisError("INVALID_REFERENCE_IMAGE", "La referencia está vacía.")
    image_format = _detect_format(data)
    _preflight_raster_header(data, image_format)
    return image_format
