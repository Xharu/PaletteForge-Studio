"""FastAPI application for Palette Forge Studio (5 mandatory v1 endpoints)."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Literal

from fastapi import APIRouter, Depends, FastAPI, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from PIL import Image, UnidentifiedImageError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api_errors import ApiError
from app.admission import BUSY_RESPONSES, WorkAdmission, catalogue_work, cloud_mode, load_reference_token
from app.art_directions import ArtDirectionKey
from app.assets import (
    AssetKind,
    build_asset_kit_bundle,
    build_contrast_report,
    render_components_atlas,
    render_inventory_card,
    render_loading_screen,
)
from app.models_service import ModelsService
from app.limited_json import LimitedPredictionRoute
from app.print_poster import (
    PRINT_DPI,
    image_to_png_bytes_dpi,
    render_print_poster,
)
from app.render import (
    GenerationMode,
    PaletteContrastError,
    image_to_png_bytes,
    render_basic_poster,
    render_hud_screen,
    render_title_screen,
)
from app.repository import ArtworkRepository
from app.reference_api import router as reference_router
from app.schemas import (
    ArtworkContrastResponse,
    ArtworkListResponse,
    ArtworkPaletteResponse,
    ArtworkSummary,
    ErrorResponse,
    PaletteInput,
    PredictionResponse,
)


def _error_payload(
    code: str,
    message: str,
    details: list[dict[str, str]] | None = None,
) -> dict[str, object]:
    return {"error": {"code": code, "message": message, "details": details}}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load local datasets and ML artifacts once at startup."""
    cloud = cloud_mode()
    app.state.reference_token = load_reference_token(required=cloud)
    app.state.admission = WorkAdmission(rate_limited=cloud)
    app.state.repo = ArtworkRepository.from_files()
    app.state.models = ModelsService.from_files()
    yield


app = FastAPI(
    title="Palette Forge Studio API",
    version="1.0.0",
    description=(
        "REST API for CC0 artwork chromatic palettes, WCAG-verified game screen "
        "rendering, and experimental color-based ML predictions."
    ),
    lifespan=lifespan,
)
app.include_router(reference_router)


@app.exception_handler(ApiError)
async def api_error_handler(_request: Request, exc: ApiError) -> JSONResponse:
    headers = dict(exc.headers or {})
    if _request.url.path.startswith("/v1/reference/"):
        headers["Cache-Control"] = "no-store"
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_payload(exc.code, exc.message, exc.details),
        headers=headers,
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    details = []
    for err in exc.errors():
        loc = err.get("loc") or ()
        field = ".".join(str(part) for part in loc[1:]) if len(loc) > 1 else str(loc[0] if loc else "body")
        details.append({"field": field, "message": str(err.get("msg", "Invalid value"))})
    return JSONResponse(
        status_code=422,
        content=_error_payload("INVALID_INPUT", "The request data is not valid", details),
        headers={"Cache-Control": "no-store"} if _request.url.path.startswith("/v1/reference/") else None,
    )


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(
    _request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    code = "NOT_FOUND" if exc.status_code == 404 else "HTTP_ERROR"
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_payload(code, str(exc.detail)),
        headers={**(exc.headers or {}), "Cache-Control": "no-store"}
        if _request.url.path.startswith("/v1/reference/") else None,
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, _exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content=_error_payload("INTERNAL_ERROR", "An unexpected internal error occurred"),
        headers={"Cache-Control": "no-store"} if _request.url.path.startswith("/v1/reference/") else None,
    )


def _get_artwork_and_palette(
    repo: ArtworkRepository, artwork_id: int
) -> tuple[dict, dict]:
    artwork = repo.get_artwork(artwork_id)
    palette = repo.get_palette(artwork_id)
    if artwork is None or palette is None:
        raise ApiError(
            status_code=404,
            code="ARTWORK_NOT_FOUND",
            message=f"Artwork {artwork_id} does not exist",
        )
    return artwork, palette


@app.get(
    "/v1/artworks",
    response_model=ArtworkListResponse,
    responses={422: {"model": ErrorResponse}},
    summary="List CC0 artworks with pagination and department filter",
)
def list_artworks(
    request: Request,
    page: int = Query(1, ge=1, description="1-based page index"),
    limit: int = Query(20, ge=1, le=50, description="Items per page (1..50)"),
    department: str | None = Query(None, description="Exact department filter (case-insensitive)"),
    accessibility: Literal["all", "compatible", "flexible"] | None = Query(
        None,
        description="Optional WCAG 4.5:1 strict compatibility filter (all, compatible, flexible)",
    ),
) -> ArtworkListResponse:
    repo: ArtworkRepository = request.app.state.repo
    items, total = repo.list_artworks(
        page=page,
        limit=limit,
        department=department,
        accessibility=accessibility,
    )
    return ArtworkListResponse(
        items=[ArtworkSummary(**item) for item in items],
        page=page,
        limit=limit,
        total=total,
    )


@app.get(
    "/v1/artworks/{artwork_id}/palette",
    response_model=ArtworkPaletteResponse,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    summary="Get 5-color palette, semantic roles, and metadata for an artwork",
)
def get_artwork_palette(request: Request, artwork_id: int) -> ArtworkPaletteResponse:
    repo: ArtworkRepository = request.app.state.repo
    artwork, palette = _get_artwork_and_palette(repo, artwork_id)
    return ArtworkPaletteResponse(
        id=artwork["id"],
        accession_number=artwork["accession_number"],
        title=artwork["title"],
        artist=artwork["artist"],
        license=artwork["license"],
        creation_date_earliest=artwork.get("creation_date_earliest"),
        department=artwork.get("department"),
        culture=artwork.get("culture"),
        palette=palette["palette"],
        roles=palette["roles"],
    )


@app.get(
    "/v1/artworks/{artwork_id}/palette.png",
    dependencies=[Depends(catalogue_work)],
    response_class=Response,
    responses={
        **BUSY_RESPONSES,
        200: {"content": {"image/png": {}}, "description": "Vertical chromatic poster PNG"},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Render basic chromatic poster PNG (1240x1754)",
)
def get_artwork_palette_png(request: Request, artwork_id: int) -> Response:
    repo: ArtworkRepository = request.app.state.repo
    artwork, palette = _get_artwork_and_palette(repo, artwork_id)
    img_path = repo.get_cached_image_path(artwork_id)
    if not img_path.exists():
        raise ApiError(
            status_code=503,
            code="CACHE_UNAVAILABLE",
            message=(
                f"Cached image for artwork {artwork_id} is unavailable. "
                "Run scripts/hydrate_cache.py to restore local cache."
            ),
        )
    try:
        with Image.open(img_path) as src_img:
            poster_img, _ = render_basic_poster(artwork, palette, src_img)
    except (OSError, UnidentifiedImageError) as exc:
        raise ApiError(
            status_code=503,
            code="CACHE_UNAVAILABLE",
            message=f"Cached image for artwork {artwork_id} could not be read.",
        ) from exc

    return Response(content=image_to_png_bytes(poster_img), media_type="image/png")


@app.get(
    "/v1/artworks/{artwork_id}/theme.png",
    dependencies=[Depends(catalogue_work)],
    response_class=Response,
    responses={
        **BUSY_RESPONSES,
        200: {"content": {"image/png": {}}, "description": "Strict 5-color game screen PNG"},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Render strict 5-color game title or HUD screen PNG (1920x1080)",
)
def get_artwork_theme_png(
    request: Request,
    artwork_id: int,
    screen: Literal["title", "hud"] = Query("title", description="Screen kind: title or hud"),
    variant: ArtDirectionKey = Query("NOCTURNE", description="Art direction style variant"),
    mode: GenerationMode = Query("strict", description="Color mode: strict (5 colors) or flexible"),
) -> Response:
    repo: ArtworkRepository = request.app.state.repo
    artwork, palette = _get_artwork_and_palette(repo, artwork_id)
    try:
        if screen == "title":
            img, _, _ = render_title_screen(artwork, palette, variant=variant, mode=mode)
        else:
            img, _, _ = render_hud_screen(artwork, palette, variant=variant, mode=mode)
    except PaletteContrastError as exc:
        raise ApiError(
            status_code=422,
            code="PALETTE_CONTRAST_UNAVAILABLE",
            message=str(exc),
            details=[
                {
                    "field": "palette",
                    "message": f"Maximum observed contrast ratio is {exc.max_ratio:.2f}:1 (< 4.5:1).",
                }
            ],
        ) from exc

    return Response(content=image_to_png_bytes(img), media_type="image/png")


_prediction_router = APIRouter(route_class=LimitedPredictionRoute)


@_prediction_router.post(
    "/v1/predictions",
    dependencies=[Depends(catalogue_work)],
    response_model=PredictionResponse,
    responses={**BUSY_RESPONSES, 413: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    summary="Predict creation year and museum department from a 5-color palette",
)
def predict_from_palette(request: Request, payload: PaletteInput) -> PredictionResponse:
    models: ModelsService = request.app.state.models
    result = models.predict(payload.colors, payload.shares)
    return PredictionResponse(**result)


app.include_router(_prediction_router)


@app.get(
    "/v1/artworks/{artwork_id}/assets/{kind}.png",
    dependencies=[Depends(catalogue_work)],
    response_class=Response,
    responses={
        **BUSY_RESPONSES,
        200: {"content": {"image/png": {}}, "description": "Game Asset Kit PNG (card/loading/components)"},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Render Game Asset Kit PNG (card 512x768 RGBA, loading 1920x1080, components 1024x1024 RGBA)",
)
def get_artwork_asset_png(
    request: Request,
    artwork_id: int,
    kind: AssetKind,
    variant: ArtDirectionKey = Query("NOCTURNE", description="Art direction style variant"),
    mode: GenerationMode = Query("strict", description="Color mode: strict (5 colors) or flexible"),
) -> Response:
    repo: ArtworkRepository = request.app.state.repo
    artwork, palette = _get_artwork_and_palette(repo, artwork_id)
    try:
        if kind == "card":
            img, _, _ = render_inventory_card(artwork, palette, variant=variant, mode=mode)
        elif kind == "loading":
            img, _, _ = render_loading_screen(artwork, palette, variant=variant, mode=mode)
        else:
            img, _, _, _ = render_components_atlas(artwork, palette, variant=variant, mode=mode)
    except PaletteContrastError as exc:
        raise ApiError(
            status_code=422,
            code="PALETTE_CONTRAST_UNAVAILABLE",
            message=str(exc),
            details=[
                {
                    "field": "palette",
                    "message": f"Maximum observed contrast ratio is {exc.max_ratio:.2f}:1 (< 4.5:1).",
                }
            ],
        ) from exc

    return Response(content=image_to_png_bytes(img), media_type="image/png")


@app.get(
    "/v1/artworks/{artwork_id}/assets.zip",
    dependencies=[Depends(catalogue_work)],
    response_class=Response,
    responses={
        **BUSY_RESPONSES,
        200: {"content": {"application/zip": {}}, "description": "Deterministic Game Asset Kit ZIP"},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Download Game Asset Kit ZIP (card.png, loading.png, components.png, manifest.json, credits.json)",
)
def get_artwork_assets_zip(
    request: Request,
    artwork_id: int,
    variant: ArtDirectionKey = Query("NOCTURNE", description="Art direction style variant"),
    mode: GenerationMode = Query("strict", description="Color mode: strict (5 colors) or flexible"),
) -> Response:
    repo: ArtworkRepository = request.app.state.repo
    artwork, palette = _get_artwork_and_palette(repo, artwork_id)
    try:
        bundle = build_asset_kit_bundle(artwork, palette, variant=variant, mode=mode)
    except PaletteContrastError as exc:
        raise ApiError(
            status_code=422,
            code="PALETTE_CONTRAST_UNAVAILABLE",
            message=str(exc),
            details=[
                {
                    "field": "palette",
                    "message": f"Maximum observed contrast ratio is {exc.max_ratio:.2f}:1 (< 4.5:1).",
                }
            ],
        ) from exc

    suffix = "kit.zip" if mode == "strict" else "flexible_kit.zip"
    filename = f"paletteforge_{artwork_id}_{variant.lower()}_{suffix}"
    return Response(
        content=bundle["zip_bytes"],
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get(
    "/v1/artworks/{artwork_id}/contrast",
    response_model=ArtworkContrastResponse,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    summary="Get full WCAG 2.1 pairwise contrast report and functional role mapping",
)
def get_artwork_contrast(request: Request, artwork_id: int) -> ArtworkContrastResponse:
    repo: ArtworkRepository = request.app.state.repo
    _, palette = _get_artwork_and_palette(repo, artwork_id)
    report = build_contrast_report(artwork_id, palette)
    return ArtworkContrastResponse(**report)


@app.get(
    "/v1/artworks/{artwork_id}/print.png",
    dependencies=[Depends(catalogue_work)],
    response_class=Response,
    responses={
        **BUSY_RESPONSES,
        200: {"content": {"image/png": {}}, "description": "A4 300 DPI editorial print poster PNG (2480x3508)"},
        404: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
    summary="Render high-resolution A4 300 DPI editorial print poster PNG (2480x3508)",
)
def get_artwork_print_png(
    request: Request,
    artwork_id: int,
    variant: ArtDirectionKey = Query("NOCTURNE", description="Editorial print style variant"),
) -> Response:
    repo: ArtworkRepository = request.app.state.repo
    artwork, palette = _get_artwork_and_palette(repo, artwork_id)
    img_path = repo.get_cached_image_path(artwork_id)
    if not img_path.exists():
        raise ApiError(
            status_code=503,
            code="CACHE_UNAVAILABLE",
            message=(
                f"Cached image for artwork {artwork_id} is unavailable. "
                "Run scripts/hydrate_cache.py to restore local cache."
            ),
        )
    try:
        with Image.open(img_path) as src_img:
            poster_img, _ = render_print_poster(artwork, palette, src_img, variant=variant)
    except (OSError, UnidentifiedImageError) as exc:
        raise ApiError(
            status_code=503,
            code="CACHE_UNAVAILABLE",
            message=f"Cached image for artwork {artwork_id} could not be read.",
        ) from exc

    filename = f"paletteforge_{artwork_id}_{variant.lower()}_print_a4.png"
    return Response(
        content=image_to_png_bytes_dpi(poster_img, PRINT_DPI),
        media_type="image/png",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )
