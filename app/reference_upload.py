"""Parse a tightly bounded, single-image multipart request without disk spooling."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field

from anyio import fail_after
from fastapi import Request
from python_multipart import MultipartParser
from python_multipart.exceptions import FormParserError
from python_multipart.multipart import parse_options_header
from starlette.requests import ClientDisconnect

from app.api_errors import ApiError
from app.reference_images import MAX_REFERENCE_BYTES

MAX_OPTIONS_BYTES = 8_192
MAX_REQUEST_BYTES = MAX_REFERENCE_BYTES + 16_384
MAX_HEADER_BYTES = 2_048
UPLOAD_TIMEOUT_SECONDS = 20
_MIME_BOUNDARY = re.compile(rb"[A-Za-z0-9'()+_,./:=?-]{1,70}")
_QUIET_PARSER_LOG = logging.Logger("paletteforge.multipart", logging.CRITICAL + 1)


def _invalid() -> ApiError:
    return ApiError(422, "INVALID_MULTIPART", "Envía un campo image y, opcionalmente, options como texto JSON.")


def _too_large() -> ApiError:
    return ApiError(413, "REFERENCE_TOO_LARGE", "La solicitud excede el límite de la referencia o su formulario.")


@dataclass
class _Parts:
    values: dict[bytes, bytearray] = field(default_factory=dict)
    name: bytes | None = None
    field_name: bytearray = field(default_factory=bytearray)
    field_value: bytearray = field(default_factory=bytearray)
    disposition: bytes | None = None
    header_size: int = 0
    complete: bool = False

    def begin(self) -> None:
        if len(self.values) >= 2:
            raise _invalid()
        self.name = self.disposition = None
        self.header_size = 0

    def _header(self, target: bytearray, data: bytes, start: int, end: int) -> None:
        self.header_size += end - start
        if self.header_size > MAX_HEADER_BYTES:
            raise _too_large()
        target.extend(data[start:end])

    def header_field(self, data: bytes, start: int, end: int) -> None:
        self._header(self.field_name, data, start, end)

    def header_value(self, data: bytes, start: int, end: int) -> None:
        self._header(self.field_value, data, start, end)

    def header_end(self) -> None:
        if self.field_name.lower() == b"content-disposition":
            if self.disposition is not None:
                raise _invalid()
            self.disposition = bytes(self.field_value)
        self.field_name.clear()
        self.field_value.clear()

    def headers_finished(self) -> None:
        disposition, params = parse_options_header(self.disposition or b"")
        name = params.get(b"name")
        if (disposition != b"form-data" or name not in (b"image", b"options") or name in self.values
                or (name == b"options" and b"filename" in params)):
            raise _invalid()
        self.name = name
        self.values[name] = bytearray()
        self.disposition = None

    def data(self, chunk: bytes, start: int, end: int) -> None:
        if self.name is None:
            raise _invalid()
        value = self.values[self.name]
        limit = MAX_REFERENCE_BYTES if self.name == b"image" else MAX_OPTIONS_BYTES
        if len(value) + end - start > limit:
            raise _too_large()
        value.extend(memoryview(chunk)[start:end])

    def end(self) -> None:
        self.complete = True


async def read_reference_upload(request: Request) -> tuple[bytes, bytes | None]:
    content_type = request.headers.get("content-type", "")
    if len(content_type) > MAX_HEADER_BYTES or request.headers.get("content-encoding", "identity") != "identity":
        raise ApiError(415, "UNSUPPORTED_REFERENCE_FORMAT", "Se requiere multipart/form-data sin compresión HTTP.")
    media, options = parse_options_header(content_type)
    if media != b"multipart/form-data":
        raise ApiError(415, "UNSUPPORTED_REFERENCE_FORMAT", "Se requiere multipart/form-data.")
    boundary = options.get(b"boundary", b"")
    if not _MIME_BOUNDARY.fullmatch(boundary):
        raise _invalid()
    length = request.headers.get("content-length")
    if length is not None:
        if not re.fullmatch(r"[0-9]{1,20}", length):
            raise _invalid()
        if int(length) > MAX_REQUEST_BYTES:
            raise _too_large()

    parts = _Parts()
    parser = MultipartParser(boundary, {
        "on_part_begin": parts.begin, "on_header_field": parts.header_field,
        "on_header_value": parts.header_value, "on_header_end": parts.header_end,
        "on_headers_finished": parts.headers_finished, "on_part_data": parts.data, "on_end": parts.end,
    })
    parser.logger = _QUIET_PARSER_LOG
    size = 0
    try:
        with fail_after(UPLOAD_TIMEOUT_SECONDS):
            async for chunk in request.stream():
                size += len(chunk)
                if size > MAX_REQUEST_BYTES:
                    raise _too_large()
                parser.write(chunk)
            parser.finalize()
    except TimeoutError:
        raise ApiError(503, "REFERENCE_UPLOAD_TIMEOUT", "Se agotó el tiempo de lectura de la imagen.") from None
    except (ClientDisconnect, FormParserError, UnicodeError, ValueError):
        raise _invalid() from None
    if not parts.complete or b"image" not in parts.values:
        raise _invalid()
    image = bytes(parts.values.pop(b"image"))
    return image, bytes(parts.values[b"options"]) if b"options" in parts.values else None
