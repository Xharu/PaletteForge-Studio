"""Centralized HTTP client for Palette Forge Studio REST API."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

import requests

import os

DEFAULT_API_URL: str = os.getenv("PALETTEFORGE_API_URL", "http://127.0.0.1:8000").rstrip("/")
CLOUD_MODE = os.getenv("PALETTEFORGE_CLOUD_MODE", "").lower() == "true"
DEFAULT_TIMEOUT_SECONDS: float = 15.0
RENDER_TIMEOUT_SECONDS: float = 45.0
REFERENCE_TIMEOUT = (5.0, 55.0)
CLOUD_REFERENCE_TIMEOUT = (5.0, 75.0)


@dataclass(frozen=True)
class ReferenceDownload:
    data: bytes
    mime: str
    metadata: dict[str, str]


class ApiClientError(Exception):
    """Structured error raised when an API request fails or returns >= 400."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        code: str = "API_ERROR",
        details: list[dict[str, Any]] | None = None,
        retry_after: int | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details or []
        self.retry_after = retry_after


class PaletteForgeClient:
    """Thin HTTP client consuming only FastAPI endpoints."""

    def __init__(
        self,
        base_url: str = DEFAULT_API_URL,
        session: requests.Session | None = None,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
    ) -> None:
        self.base_url = base_url.strip().rstrip("/") or DEFAULT_API_URL
        self.session = session or requests.Session()
        self.timeout = timeout

    def _url(self, path: str) -> str:
        clean_path = path if path.startswith("/") else f"/{path}"
        return f"{self.base_url}{clean_path}"

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        json_body: dict[str, Any] | None = None,
        timeout: float | tuple[float, float] | None = None,
        multipart: dict[str, Any] | None = None,
        authorization: str | None = None,
    ) -> requests.Response:
        if CLOUD_MODE and not self.supports_private_reference():
            raise ApiClientError("Creative Studio requiere el origen HTTPS configurado por el operador.",
                                 code="REFERENCE_BACKEND_NOT_CONFIGURED")
        url = self._url(path)
        req_timeout = self.timeout if timeout is None else timeout
        try:
            options: dict[str, Any] = {}
            if multipart is not None:
                options["files"] = multipart
            if multipart is not None or CLOUD_MODE:
                options["allow_redirects"] = False
            if authorization is not None:
                options["headers"] = {"Authorization": authorization}
            response = self.session.request(
                method=method,
                url=url,
                params=params,
                json=json_body,
                timeout=req_timeout,
                **options,
            )
        except requests.Timeout as exc:
            raise ApiClientError(
                f"Tiempo de espera agotado al conectar con {url}.",
                code="TIMEOUT_ERROR",
            ) from exc
        except requests.ConnectionError as exc:
            raise ApiClientError(
                f"No se pudo conectar con la API en {self.base_url}. Verifica que FastAPI esté activo.",
                code="CONNECTION_ERROR",
            ) from exc
        except requests.RequestException as exc:
            raise ApiClientError(
                f"Error de red al consultar {url}: {exc}",
                code="REQUEST_ERROR",
            ) from exc

        if (multipart is not None or CLOUD_MODE) and 300 <= response.status_code < 400:
            raise ApiClientError("El servicio de referencias respondió con una redirección.",
                                 code="REFERENCE_REDIRECT_DENIED")
        if response.status_code >= 400:
            raise self._parse_error_response(response)
        return response

    @staticmethod
    def _parse_error_response(response: requests.Response) -> ApiClientError:
        code = f"HTTP_{response.status_code}"
        message = f"La API respondió con estado {response.status_code}."
        details: list[dict[str, Any]] | None = None
        try:
            payload = response.json()
        except ValueError:
            payload = None

        if isinstance(payload, dict) and isinstance(payload.get("error"), dict):
            err = payload["error"]
            code = str(err.get("code") or code)
            message = str(err.get("message") or message)
            raw_details = err.get("details")
            if isinstance(raw_details, list):
                details = raw_details

        retry = getattr(response, "headers", {}).get("Retry-After", "") if response.status_code in (429, 503) else ""
        return ApiClientError(
            message=message,
            status_code=response.status_code,
            code=code,
            details=details,
            retry_after=int(retry) if retry.isascii() and retry.isdecimal() and len(retry) <= 3 else None,
        )

    def check_connection(self) -> dict[str, Any]:
        """Verify API availability using a minimal paginated request."""
        return self.list_artworks(page=1, limit=1)

    def list_artworks(
        self,
        page: int = 1,
        limit: int = 20,
        department: str | None = None,
        accessibility: str | None = None,
    ) -> dict[str, Any]:
        """Fetch paginated artwork metadata from GET /v1/artworks."""
        params: dict[str, Any] = {"page": page, "limit": limit}
        if department and department.strip():
            params["department"] = department.strip()
        if accessibility and accessibility.strip() and accessibility.strip().lower() != "all":
            params["accessibility"] = accessibility.strip().lower()
        resp = self._request("GET", "/v1/artworks", params=params)
        return resp.json()

    def get_artwork_palette(self, artwork_id: int) -> dict[str, Any]:
        """Fetch 5-color palette, semantic roles, and metadata."""
        resp = self._request("GET", f"/v1/artworks/{int(artwork_id)}/palette")
        return resp.json()

    def get_artwork_contrast(self, artwork_id: int) -> dict[str, Any]:
        """Fetch WCAG 2.1 pairwise contrast report (20 ordered pairs)."""
        resp = self._request("GET", f"/v1/artworks/{int(artwork_id)}/contrast")
        return resp.json()

    def get_poster_png(self, artwork_id: int) -> bytes:
        """Fetch basic chromatic poster PNG (1240x1754)."""
        resp = self._request(
            "GET",
            f"/v1/artworks/{int(artwork_id)}/palette.png",
            timeout=RENDER_TIMEOUT_SECONDS,
        )
        return resp.content

    def get_print_png(self, artwork_id: int, variant: str = "NOCTURNE") -> bytes:
        """Fetch high-resolution A4 300 DPI editorial print poster PNG (2480x3508)."""
        resp = self._request(
            "GET",
            f"/v1/artworks/{int(artwork_id)}/print.png",
            params={"variant": variant},
            timeout=RENDER_TIMEOUT_SECONDS,
        )
        return resp.content

    def get_theme_png(
        self,
        artwork_id: int,
        screen: str = "title",
        variant: str = "NOCTURNE",
        mode: str = "strict",
    ) -> bytes:
        """Fetch game screen PNG (title or hud) in strict or flexible mode."""
        resp = self._request(
            "GET",
            f"/v1/artworks/{int(artwork_id)}/theme.png",
            params={"screen": screen, "variant": variant, "mode": mode},
            timeout=RENDER_TIMEOUT_SECONDS,
        )
        return resp.content

    def get_asset_png(
        self,
        artwork_id: int,
        kind: str,
        variant: str = "NOCTURNE",
        mode: str = "strict",
    ) -> bytes:
        """Fetch Game Asset Kit PNG (card, loading, components) in strict or flexible mode."""
        resp = self._request(
            "GET",
            f"/v1/artworks/{int(artwork_id)}/assets/{kind}.png",
            params={"variant": variant, "mode": mode},
            timeout=RENDER_TIMEOUT_SECONDS,
        )
        return resp.content

    def get_assets_zip(
        self,
        artwork_id: int,
        variant: str = "NOCTURNE",
        mode: str = "strict",
    ) -> bytes:
        """Fetch deterministic Game Asset Kit ZIP bundle in strict or flexible mode."""
        resp = self._request(
            "GET",
            f"/v1/artworks/{int(artwork_id)}/assets.zip",
            params={"variant": variant, "mode": mode},
            timeout=RENDER_TIMEOUT_SECONDS,
        )
        return resp.content

    def predict(self, colors: list[str], shares: list[float]) -> dict[str, Any]:
        """Run experimental year and department prediction via POST /v1/predictions."""
        resp = self._request(
            "POST",
            "/v1/predictions",
            json_body={"colors": colors, "shares": shares},
        )
        return resp.json()

    def supports_private_reference(self) -> bool:
        """Private uploads use only the operator-configured backend."""
        if self.base_url != DEFAULT_API_URL:
            return False
        try:
            endpoint = urlsplit(self.base_url)
        except ValueError:
            return False
        return not any((
            endpoint.username, endpoint.password, endpoint.query, endpoint.fragment,
        )) and bool(endpoint.hostname) and (
            endpoint.scheme == "https" or
            (not CLOUD_MODE and endpoint.scheme == "http" and endpoint.hostname in ("127.0.0.1", "::1", "localhost"))
        )

    def _reference_request(self, path: str, image: bytes,
                           options: dict[str, Any] | None = None) -> requests.Response:
        if not self.supports_private_reference():
            raise ApiClientError("La imagen solo se puede enviar al backend configurado por el operador.",
                                 code="REFERENCE_BACKEND_NOT_CONFIGURED")
        token = os.getenv("PALETTEFORGE_REFERENCE_TOKEN")
        if CLOUD_MODE and not token:
            raise ApiClientError("El operador debe configurar el acceso a Reference Studio.",
                                 code="REFERENCE_AUTH_REQUIRED")
        fields: dict[str, Any] = {"image": ("reference.bin", image, "application/octet-stream")}
        if options is not None:
            fields["options"] = (None, json.dumps(options, ensure_ascii=False, allow_nan=False), "application/json")
        timeout = CLOUD_REFERENCE_TIMEOUT if CLOUD_MODE else REFERENCE_TIMEOUT
        return self._request("POST", f"/v1/reference/{path}", timeout=timeout, multipart=fields,
                             authorization=f"Bearer {token}" if token else None)

    @staticmethod
    def _reference_json(response: requests.Response) -> dict[str, Any]:
        try:
            value = response.json()
            if isinstance(value, dict):
                return value
        except ValueError:
            pass
        raise ApiClientError("El backend devolvió un JSON inesperado.", code="INVALID_REFERENCE_RESPONSE")

    def analyze_reference(self, image: bytes) -> dict[str, Any]:
        value = self._reference_json(self._reference_request("analyze", image))
        if value.get("sha256") != hashlib.sha256(image).hexdigest():
            raise ApiClientError("El análisis no coincide con esta referencia.", code="REFERENCE_HASH_MISMATCH")
        return value

    def predict_reference(self, image: bytes, digest: str) -> dict[str, Any]:
        value = self._reference_json(self._reference_request("predictions", image, {"expected_sha256": digest}))
        if value.get("reference_hash") != digest:
            raise ApiClientError("La predicción no coincide con esta referencia.", code="REFERENCE_HASH_MISMATCH")
        return value

    def get_reference_download(self, image: bytes, kind: str, options: dict[str, Any]) -> ReferenceDownload:
        paths = {
            "title": "theme.png?screen=title", "hud": "theme.png?screen=hud",
            "card": "assets/card.png", "loading": "assets/loading.png", "components": "assets/components.png",
            "poster": "poster.png", "print": "print.png", "kit": "assets.zip",
        }
        if kind not in paths:
            raise ValueError("Tipo de recurso no admitido")
        response = self._reference_request(paths[kind], image, options)
        mime = "application/zip" if kind == "kit" else "image/png"
        if response.headers.get("Content-Type", "").split(";")[0] != mime:
            raise ApiClientError("El backend devolvió un formato inesperado.", code="INVALID_REFERENCE_RESPONSE")
        if response.headers.get("X-Reference-SHA256") != options["expected_sha256"]:
            raise ApiClientError("El recurso no coincide con esta referencia.", code="REFERENCE_HASH_MISMATCH")
        return ReferenceDownload(response.content, mime, {
            key.lower(): value for key, value in response.headers.items() if key.lower().startswith("x-")
        })
