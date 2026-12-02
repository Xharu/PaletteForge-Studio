"""Stateless HTTP adapter for the existing reference analysis and guided engine."""

from __future__ import annotations

from dataclasses import asdict
from hmac import compare_digest
from time import perf_counter
from typing import Annotated, Any, Callable, Literal

from anyio import to_thread
from fastapi import APIRouter, Depends, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.api_errors import ApiError
from app.art_directions import ArtDirectionKey
from app.assets import AssetKind
from app.generation_context import GenerationContext, context_from_reference
from app.guidance import CONTENT_LIMITS, ENGINE_VERSION, AnalysisLevel, CreativeContent, CreativeSettings
from app.models_service import ModelsService
from app.reference_analysis import ReferenceAnalysis, ReferenceAnalysisError, analyze_reference
from app.reference_generation import ResourceKind, generate_kit, generate_resource
from app.reference_upload import read_reference_upload
from app.render import GenerationMode, PaletteContrastError, ScreenKind
from app.schemas import ErrorResponse, PaletteColorItem, PaletteRoles, PredictionResponse

router = APIRouter(prefix="/v1/reference", tags=["Reference Studio"])
_bearer = HTTPBearer(auto_error=False, scheme_name="ReferenceService")
_PRIVATE = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
_ERROR_RESPONSES = {status: {"model": ErrorResponse} for status in (401, 413, 415, 422, 429, 500, 503)}


class ReferenceContentInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    game_name: str | None = Field(None, max_length=CONTENT_LIMITS["game_name"])
    subtitle: str | None = Field(None, max_length=CONTENT_LIMITS["subtitle"])
    universe_name: str | None = Field(None, max_length=CONTENT_LIMITS["universe_name"])
    item_name: str | None = Field(None, max_length=CONTENT_LIMITS["item_name"])
    description: str | None = Field(None, max_length=CONTENT_LIMITS["description"])
    poster_title: str | None = Field(None, max_length=CONTENT_LIMITS["poster_title"])
    project_name: str | None = Field(None, max_length=CONTENT_LIMITS["project_name"])


class ReferenceOptions(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    theme: ArtDirectionKey | Literal["AUTO"] = "AUTO"
    mode: GenerationMode = "strict"
    level: AnalysisLevel = "palette"
    influence: float = Field(0, ge=0, le=100, allow_inf_nan=False)
    seed: int = Field(42, ge=0, lt=2**32)
    variation: bool = False
    content: ReferenceContentInput = Field(default_factory=ReferenceContentInput)
    include_original: bool = False
    expected_sha256: str | None = Field(None, pattern=r"^[0-9a-f]{64}$")

    def settings(self) -> CreativeSettings:
        return CreativeSettings(
            theme=self.theme, mode=self.mode, level=self.level, influence=self.influence,
            seed=self.seed, variation=self.variation, content=CreativeContent(**self.content.model_dump()),
        )


class ReferenceAnalysisResponse(BaseModel):
    reference_id: str
    sha256: str
    format: Literal["PNG", "JPEG", "WEBP"]
    original_dimensions: tuple[int, int]
    oriented_dimensions: tuple[int, int]
    palette_dimensions: tuple[int, int]
    descriptor_dimensions: tuple[int, int]
    palette: list[PaletteColorItem]
    roles: PaletteRoles
    features: dict[str, float]
    chromatic: dict[str, Any]
    contrast: dict[str, Any]
    visual: dict[str, Any]
    strict_compatible: bool
    flexible_compatible: bool
    recommendation: dict[str, Any]
    warnings: list[str]
    engine_version: str
    generation_engine_version: str
    processing_ms: float


class ReferencePredictionResponse(PredictionResponse):
    reference_hash: str
    experimental: Literal[True] = True
    warnings: list[str]


_IMAGE_FIELD = {"type": "string", "format": "binary", "description": "PNG, JPEG or WebP; maximum 10 MB."}
_MULTIPART = {
    "requestBody": {"required": True, "content": {"multipart/form-data": {"schema": {
        "type": "object", "required": ["image"], "properties": {
            "image": _IMAGE_FIELD,
            "options": {"type": "string", "description": "Optional JSON text containing expected_sha256."},
        },
    }}}},
}
_GENERATION_MULTIPART = {
    "requestBody": {"required": True, "content": {"multipart/form-data": {"schema": {
        "type": "object", "required": ["image"], "properties": {
            "image": _IMAGE_FIELD,
            "options": {"type": "string", "description": "JSON text, not a file. See x-options-schema.",
                        "example": '{"theme":"AUTO","level":"composition","influence":50,"mode":"strict"}'},
        },
    }}}},
    "x-options-schema": ReferenceOptions.model_json_schema(),
}
_PNG = {**_ERROR_RESPONSES, 200: {"content": {"image/png": {}}, "description": "Generated PNG"}}
_ZIP = {**_ERROR_RESPONSES, 200: {"content": {"application/zip": {}}, "description": "Kit with manifest and credits"}}


async def _upload(request: Request, credential: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]):
    token = request.app.state.reference_token
    if token is not None:
        supplied = credential.credentials.encode("latin-1") if credential else b""
        if (len(request.headers.getlist("authorization")) != 1 or len(supplied) > 128
                or not compare_digest(token, supplied)):
            raise ApiError(401, "REFERENCE_AUTH_REQUIRED", "El servicio de referencias requiere autorización.",
                           headers={"WWW-Authenticate": "Bearer"})
    path = request.scope["route"].path
    cost = 4 if path.endswith(("/poster.png", "/print.png", "/assets.zip")) else 1 if path.endswith("/analyze") else 2
    with request.app.state.admission.claim(cost, reference=True):
        image, raw_options = await read_reference_upload(request)
        try:
            options = ReferenceOptions.model_validate_json(raw_options) if raw_options is not None else ReferenceOptions()
        except ValidationError:
            raise ApiError(422, "INVALID_REFERENCE_OPTIONS", "Las opciones JSON no cumplen el contrato.") from None
        yield image, options


Upload = Annotated[tuple[bytes, ReferenceOptions], Depends(_upload)]


def _context(upload: tuple[bytes, ReferenceOptions]) -> tuple[ReferenceAnalysis, GenerationContext]:
    image, options = upload
    settings = options.settings()
    analysis = analyze_reference(image)
    if options.expected_sha256 is not None and analysis["sha256"] != options.expected_sha256:
        raise ApiError(422, "REFERENCE_HASH_MISMATCH", "La imagen reenviada difiere de la referencia analizada.")
    return analysis, context_from_reference(analysis, settings)


async def _process(action: Callable[[], Any]) -> Any:
    try:
        # Default cancellation waits for the thread before releasing the request slot.
        return await to_thread.run_sync(action)
    except ReferenceAnalysisError as exc:
        status = {"REFERENCE_TOO_LARGE": 413, "UNSUPPORTED_REFERENCE_FORMAT": 415}.get(exc.code, 422)
        raise ApiError(status, exc.code, str(exc)) from None
    except PaletteContrastError as exc:
        raise ApiError(422, "PALETTE_CONTRAST_UNAVAILABLE", "La paleta no cumple el contraste requerido.",
                       [{"field": "palette", "message": f"Contraste disponible: {exc.max_ratio:.2f}:1."}]) from None
    except ApiError:
        raise
    except ValueError:
        raise ApiError(422, "INVALID_REFERENCE_OPTIONS", "El contenido o los parámetros no caben en el recurso.") from None
    except Exception:
        raise ApiError(500, "REFERENCE_PROCESSING_ERROR", "No se pudo completar el procesamiento.") from None


def _analysis_only(upload: tuple[bytes, ReferenceOptions]) -> None:
    if upload[1].model_fields_set - {"expected_sha256"}:
        raise ApiError(422, "INVALID_REFERENCE_OPTIONS", "Esta operación solo admite expected_sha256.")


@router.post("/analyze", response_model=ReferenceAnalysisResponse, responses=_ERROR_RESPONSES, openapi_extra=_MULTIPART)
async def analyze(upload: Upload, response: Response) -> dict[str, Any]:
    """Analyze a private reference and return five heuristic art-direction affinities."""
    _analysis_only(upload)

    def work() -> dict[str, Any]:
        started = perf_counter()
        analysis, context = _context(upload)
        return {
            **analysis, "warnings": list(context.warnings), "strict_compatible": bool(analysis["contrast"]["aa_pairs"]),
            "flexible_compatible": True, "recommendation": asdict(context.recommendation),
            "generation_engine_version": ENGINE_VERSION, "processing_ms": round((perf_counter()-started)*1000, 3),
        }

    response.headers.update(_PRIVATE)
    return await _process(work)


def _download(payload: bytes, manifest: dict[str, Any], kind: str, media: str) -> Response:
    extension = "zip" if kind == "kit" else "png"
    composition = manifest["composition"]
    headers = {
        **_PRIVATE, "Content-Disposition": f'attachment; filename="paletteforge-reference-{kind}.{extension}"',
        "X-Reference-SHA256": manifest["reference_hash"], "X-Art-Direction": manifest["variant"],
        "X-Contrast-Min": str(manifest["contrast_summary"]["min_ratio"]),
        "X-Auxiliary-Colors": ",".join(manifest["auxiliary_colors"]),
        "X-Reference-Warnings": ",".join(manifest["warnings"]),
        "X-Original-Included": str(manifest["original_included"]).lower(),
        "X-Generation-Mode": manifest["generation_mode"], "X-Generation-Level": manifest["level"],
        "X-Generation-Influence": str(manifest["influence"]), "X-Generation-Seed": str(manifest["seed"]),
        "X-Composition-Strategy": composition["strategy"], "X-Composition-Reason": composition["reason"],
        "X-Composition-Mirrored": str(composition.get("mirrored", False)).lower(),
        "X-Motif-Scale": f"{manifest['render_parameters']['scale']:.4f}",
        "X-Ornament-Density": f"{manifest['render_parameters']['density']:.4f}",
    }
    if kind != "kit":
        resource = manifest["files"][0]
        headers.update({"X-Image-Width": str(resource["width"]), "X-Image-Height": str(resource["height"])})
    return Response(payload, media_type=media, headers=headers)


async def _resource(upload: tuple[bytes, ReferenceOptions], kind: ResourceKind) -> Response:
    image, options = upload
    if options.include_original and (kind not in ("poster", "print") or options.expected_sha256 is None):
        raise ApiError(422, "REFERENCE_CONSENT_REQUIRED", "Solo se admite la imagen en pósteres y con el SHA-256 analizado.")

    def work() -> Response:
        _, context = _context(upload)
        result = generate_resource(context, kind, include_original=options.include_original,
                                   original_bytes=image if options.include_original else None)
        return _download(result.png, result.manifest, kind, "image/png")
    return await _process(work)


@router.post("/theme.png", response_class=Response, responses=_PNG, openapi_extra=_GENERATION_MULTIPART)
async def theme(upload: Upload, screen: ScreenKind = "title") -> Response:
    return await _resource(upload, screen)


@router.post("/assets/{kind}.png", response_class=Response, responses=_PNG, openapi_extra=_GENERATION_MULTIPART)
async def asset(upload: Upload, kind: AssetKind) -> Response:
    return await _resource(upload, kind)


@router.post("/poster.png", response_class=Response, responses=_PNG, openapi_extra=_GENERATION_MULTIPART)
async def poster(upload: Upload) -> Response:
    return await _resource(upload, "poster")


@router.post("/print.png", response_class=Response, responses=_PNG, openapi_extra=_GENERATION_MULTIPART)
async def print_a4(upload: Upload) -> Response:
    return await _resource(upload, "print")


@router.post("/assets.zip", response_class=Response, responses=_ZIP, openapi_extra=_GENERATION_MULTIPART)
async def kit(upload: Upload) -> Response:
    if upload[1].include_original:
        raise ApiError(422, "REFERENCE_CONSENT_REQUIRED", "El ZIP contiene solo los assets generados y sus manifiestos.")

    def work() -> Response:
        _, context = _context(upload)
        result = generate_kit(context)
        return _download(result.zip_bytes, result.manifest, "kit", "application/zip")
    return await _process(work)


@router.post("/predictions", response_model=ReferencePredictionResponse, responses=_ERROR_RESPONSES, openapi_extra=_MULTIPART)
async def predict(upload: Upload, request: Request, response: Response) -> dict[str, Any]:
    _analysis_only(upload)
    models: ModelsService = request.app.state.models

    def work() -> dict[str, Any]:
        _, context = _context(upload)
        return {**models.predict_features(context.features), "reference_hash": context.reference_hash,
                "warnings": ["EXPERIMENTAL_OUT_OF_DISTRIBUTION"]}

    response.headers.update(_PRIVATE)
    return await _process(work)
