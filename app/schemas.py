"""Pydantic v2 request, response, and error schemas for Palette Forge API."""

from __future__ import annotations

import math
import re
from typing import Annotated, Any

from pydantic import AfterValidator, BaseModel, Field, field_validator

HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


def _validate_hex_item(value: str) -> str:
    cleaned = value.strip()
    if not HEX_COLOR_RE.fullmatch(cleaned):
        raise ValueError("Color must match #RRGGBB")
    return cleaned.upper()


HexColor = Annotated[str, AfterValidator(_validate_hex_item)]


class ErrorDetail(BaseModel):
    """Single validation or domain error detail."""

    field: str
    message: str


class ErrorBody(BaseModel):
    """Unified error payload body."""

    code: str
    message: str
    details: list[ErrorDetail] | None = None


class ErrorResponse(BaseModel):
    """Top-level unified error envelope."""

    error: ErrorBody


class PaletteColorItem(BaseModel):
    """One canonical palette swatch."""

    hex: str = Field(..., examples=["#C8C5BB"])
    rgb: list[int] = Field(..., min_length=3, max_length=3, examples=[[200, 197, 187]])
    share: float = Field(..., ge=0.0, le=1.0, examples=[0.25])


class PaletteRoles(BaseModel):
    """Semantic palette roles derived from luminance and saturation."""

    dark: str = Field(..., examples=["#3B4A5F"])
    light: str = Field(..., examples=["#C8C5BB"])
    accent: str = Field(..., examples=["#BE9884"])


class ArtworkSummary(BaseModel):
    """Paginated artwork metadata item."""

    id: int
    accession_number: str
    title: str
    artist: str
    creation_date_earliest: int | None = None
    department: str | None = None
    culture: str | None = None
    license: str = "CC0"
    wcag_accessible: bool | None = None
    max_contrast_ratio: float | None = None


class ArtworkListResponse(BaseModel):
    """Paginated list envelope for GET /v1/artworks."""

    items: list[ArtworkSummary]
    page: int
    limit: int
    total: int


class ArtworkPaletteResponse(BaseModel):
    """Palette, roles, and metadata for GET /v1/artworks/{id}/palette."""

    id: int
    accession_number: str
    title: str
    artist: str
    license: str = "CC0"
    creation_date_earliest: int | None = None
    department: str | None = None
    culture: str | None = None
    palette: list[PaletteColorItem] = Field(..., min_length=5, max_length=5)
    roles: PaletteRoles


class PaletteInput(BaseModel):
    """Request body for POST /v1/predictions."""

    colors: list[HexColor] = Field(
        ...,
        min_length=5,
        max_length=5,
        examples=[["#C8C5BB", "#BE9884", "#94A1A2", "#3B4A5F", "#6E787D"]],
    )
    shares: list[float] = Field(
        ...,
        min_length=5,
        max_length=5,
        examples=[[0.25, 0.22, 0.21, 0.19, 0.13]],
    )

    @field_validator("colors", mode="before")
    @classmethod
    def check_colors_list(cls, value: Any) -> Any:
        if not isinstance(value, list):
            raise ValueError("colors must be a list of 5 HEX strings")
        return value

    @field_validator("shares", mode="before")
    @classmethod
    def reject_booleans_and_non_finite(cls, value: Any) -> Any:
        if not isinstance(value, list):
            raise ValueError("shares must be a list of 5 finite numbers")
        cleaned: list[float] = []
        for idx, item in enumerate(value):
            if isinstance(item, bool):
                raise ValueError(f"Share at index {idx} must be a number, not bool")
            try:
                num = float(item)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Share at index {idx} must be a finite number") from exc
            if not math.isfinite(num):
                raise ValueError(f"Share at index {idx} must be finite (no NaN/Inf)")
            cleaned.append(num)
        return cleaned

    @field_validator("shares")
    @classmethod
    def validate_shares_range_and_sum(cls, value: list[float]) -> list[float]:
        for idx, s in enumerate(value):
            if s < 0.0 or s > 1.0:
                raise ValueError(f"Share at index {idx} must be in [0, 1]")
        total = sum(value)
        if total <= 0.0:
            raise ValueError("Sum of shares must be greater than 0")
        if abs(total - 1.0) > 0.05:
            raise ValueError(
                f"Sum of shares must be within 1.0 +/- 0.05 (got {total:.4f})"
            )
        return value


class PredictionResponse(BaseModel):
    """Prediction response for POST /v1/predictions."""

    predicted_year: float
    predicted_department: str
    department_probabilities: dict[str, float]
    model_version: str


class ContrastPairItem(BaseModel):
    """Pairwise WCAG contrast evaluation between two palette swatches."""

    bg: str
    fg: str
    ratio: float
    passes_aa: bool


class ArtworkContrastResponse(BaseModel):
    """Response for GET /v1/artworks/{id}/contrast."""

    id: int
    accessible: bool
    min_required: float
    max_ratio: float
    best_pair: ContrastPairItem | None = None
    functional_roles: dict[str, str] | None = None
    pairs: list[ContrastPairItem]
