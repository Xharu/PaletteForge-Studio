"""Synthetic raster fixtures for the local 10E.1 engine."""

from __future__ import annotations

import hashlib
import json
import struct
import zlib
from io import BytesIO

import pytest
from PIL import Image, ImageCms

from app.contrast import contrast_ratio
from app.palette import FEATURE_NAMES, extract_palette_from_image, features_from_hex_payload
from app.reference_analysis import (
    MAX_REFERENCE_BYTES,
    MAX_REFERENCE_SIDE,
    ReferenceAnalysisError,
    analyze_reference,
)


COLORS = [
    (0, 0, 0),
    (255, 255, 255),
    (225, 32, 70),
    (26, 68, 208),
    (55, 162, 106),
    (212, 155, 48),
]


def _stripes(
    size: tuple[int, int] = (160, 96), colors: list[tuple[int, int, int]] = COLORS
) -> Image.Image:
    image = Image.new("RGB", size)
    for i, color in enumerate(colors):
        image.paste(color, (i * size[0] // len(colors), 0, (i + 1) * size[0] // len(colors), size[1]))
    return image


def _encode(image: Image.Image, image_format: str = "PNG", **options) -> bytes:
    output = BytesIO()
    image.save(output, format=image_format, **options)
    return output.getvalue()


@pytest.mark.parametrize("image_format", ["PNG", "JPEG", "WEBP"])
def test_supported_content_and_prediction_features(image_format: str) -> None:
    data = _encode(_stripes(), image_format)
    result = analyze_reference(data)

    assert result["format"] == image_format
    assert result["original_dimensions"] == result["oriented_dimensions"] == (160, 96)
    assert result["palette_dimensions"] == (80, 48)
    assert result["sha256"] == hashlib.sha256(data).hexdigest()
    assert result["reference_id"] == f"sha256:{result['sha256']}"
    assert "EXPERIMENTAL_OUT_OF_DISTRIBUTION" in result["warnings"]

    palette = result["palette"]
    shares = [item["share"] for item in palette]
    assert len({item["hex"] for item in palette}) == 5
    assert sum(shares) == pytest.approx(1.0)
    assert shares == sorted(shares, reverse=True)
    assert list(result["features"]) == list(FEATURE_NAMES)
    assert result["features"] == pytest.approx(
        features_from_hex_payload([item["hex"] for item in palette], shares), abs=1e-15
    )
    json.dumps(result, allow_nan=False)


def test_rgb_sampling_reuses_catalogue_calculation_and_exact_shares() -> None:
    image = _stripes()
    image.paste(COLORS[0], (48, 11, 114, 35))
    legacy = extract_palette_from_image(image)
    result = analyze_reference(_encode(image))

    assert result["features"] == legacy["features"]
    assert result["roles"] == legacy["roles"]
    assert [
        {**item, "share": round(item["share"], 8)} for item in result["palette"]
    ] == legacy["palette"]
    assert any(item["share"] != round(item["share"], 8) for item in result["palette"])


@pytest.mark.parametrize("count", [1, 4])
def test_rejects_low_diversity_before_interpolation(count: int) -> None:
    with pytest.raises(ReferenceAnalysisError) as error:
        analyze_reference(_encode(_stripes(colors=COLORS[:count])))
    assert error.value.code == "INSUFFICIENT_VISIBLE_COLORS"


def test_transparent_pixels_do_not_change_palette_or_visual_descriptors() -> None:
    reference = Image.new("RGBA", (160, 96), (255, 0, 255, 0))
    reference.paste(_stripes((120, 96)), (0, 0))
    recolored = Image.new("RGBA", reference.size, (0, 255, 255, 0))
    recolored.paste(reference.crop((0, 0, 120, 96)), (0, 0))

    first = analyze_reference(_encode(reference))
    second = analyze_reference(_encode(recolored))

    assert first["sha256"] != second["sha256"]
    assert first["palette"] == second["palette"]
    assert first["visual"] == second["visual"]
    assert first["visual"]["visible_fraction"] == pytest.approx(0.75)
    with pytest.raises(ReferenceAnalysisError) as error:
        analyze_reference(_encode(Image.new("RGBA", (20, 20))))
    assert error.value.code == "INSUFFICIENT_VISIBLE_COLORS"


def test_normalization_applies_orientation_and_omits_private_metadata() -> None:
    exif = Image.Exif()
    exif[274] = 6
    exif[270] = "sample private metadata"
    result = analyze_reference(_encode(_stripes(), "JPEG", exif=exif))

    assert result["original_dimensions"] == (160, 96)
    assert result["oriented_dimensions"] == (96, 160)
    assert result["palette_dimensions"] == (80, 133)
    assert "sample private metadata" not in json.dumps(result)


def test_valid_icc_profile_and_safe_fallback() -> None:
    image = _stripes()
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    normal = analyze_reference(_encode(image))
    tagged = analyze_reference(_encode(image, icc_profile=profile))
    invalid = analyze_reference(_encode(image, icc_profile=b"invalid ICC profile"))

    assert normal["palette"] == tagged["palette"] == invalid["palette"]
    assert "ICC_PROFILE_IGNORED" not in tagged["warnings"]
    assert "ICC_PROFILE_IGNORED" in invalid["warnings"]


def test_16_bit_grayscale_retains_tonal_range() -> None:
    image = Image.new("I;16", (160, 96))
    for i, value in enumerate([0, 12000, 24000, 36000, 48000, 65535]):
        image.paste(value, (i * 160 // 6, 0, (i + 1) * 160 // 6, 96))
    result = analyze_reference(_encode(image))
    assert all(r == g == b for r, g, b in (item["rgb"] for item in result["palette"]))
    assert result["contrast"]["max_ratio"] > 10


def test_higher_resolution_and_extreme_aspect_have_bounded_samples() -> None:
    large = analyze_reference(_encode(_stripes((4000, 3000))))
    tall = analyze_reference(
        _encode(_stripes((8192, 8)).transpose(Image.Transpose.TRANSPOSE))
    )
    assert large["original_dimensions"] == (4000, 3000)
    assert large["palette_dimensions"] == (80, 60)
    assert tall["palette_dimensions"] == (1, 320)
    assert tall["descriptor_dimensions"] == (1, 160)
    assert len(tall["visual"]["spatial_cells"]) == 9


def _png_header(width: int, height: int) -> bytes:
    chunk = b"IHDR" + struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + chunk + struct.pack(">I", zlib.crc32(chunk))


@pytest.mark.parametrize("width,height", [(MAX_REFERENCE_SIDE + 1, 32), (4001, 3000), (100_000, 100_000)])
def test_dimension_limits_before_decoding(width: int, height: int) -> None:
    # An IDAT header lets Pillow identify the image without any pixels to decode.
    data = _png_header(width, height) + struct.pack(">I", 0) + b"IDAT"
    with pytest.raises(ReferenceAnalysisError) as error:
        analyze_reference(data)
    assert error.value.code == "REFERENCE_TOO_LARGE"


@pytest.mark.parametrize(
    "chunk,payload",
    [
        (b"VP8X", bytes(4) + (8192).to_bytes(3, "little") + (39).to_bytes(3, "little")),
        (b"VP8L", b"\x2f" + (8192 | (39 << 14)).to_bytes(4, "little")),
        (b"VP8 ", b"\x00\x00\x00\x9d\x01\x2a" + struct.pack("<HH", 8193, 40)),
    ],
)
def test_webp_limits_before_native_decoder(chunk: bytes, payload: bytes, monkeypatch) -> None:
    def fail_on_open(*args, **kwargs):
        pytest.fail("Pillow attempted to allocate an oversized WebP canvas")

    monkeypatch.setattr(Image, "open", fail_on_open)
    body = b"WEBP" + chunk + struct.pack("<I", len(payload)) + payload
    with pytest.raises(ReferenceAnalysisError) as error:
        analyze_reference(b"RIFF" + struct.pack("<I", len(body)) + body)
    assert error.value.code == "REFERENCE_TOO_LARGE"


def test_lossless_webp_with_transparency() -> None:
    image = Image.new("RGBA", (160, 96))
    image.paste(_stripes((120, 96)), (0, 0))
    result = analyze_reference(_encode(image, "WEBP", lossless=True))
    assert result["format"] == "WEBP"
    assert result["visual"]["visible_fraction"] == pytest.approx(0.75)


def test_byte_limit_before_examining_content() -> None:
    with pytest.raises(ReferenceAnalysisError) as error:
        analyze_reference(b"x" * (MAX_REFERENCE_BYTES + 1))
    assert error.value.code == "REFERENCE_TOO_LARGE"


@pytest.mark.parametrize(
    "data",
    [b"<svg/>", b"%PDF-1.7", b"PK\x03\x04", b"MZ", b"https://example.test/hidden.png", b"GIF89a"],
)
def test_unsupported_content(data: bytes) -> None:
    with pytest.raises(ReferenceAnalysisError) as error:
        analyze_reference(data)
    assert error.value.code == "UNSUPPORTED_REFERENCE_FORMAT"


@pytest.mark.parametrize("image_format", ["PNG", "WEBP"])
def test_animated_rasters_are_rejected(image_format: str) -> None:
    frames = [_stripes(), Image.new("RGB", (160, 96), COLORS[2])]
    data = _encode(frames[0], image_format, save_all=True, append_images=frames[1:], duration=100)
    with pytest.raises(ReferenceAnalysisError) as error:
        analyze_reference(data)
    assert error.value.code == "UNSUPPORTED_REFERENCE_FORMAT"


def test_empty_corrupt_and_truncated_images() -> None:
    png = _encode(_stripes())
    jpeg = _encode(_stripes(), "JPEG")
    for data in [b"", b"\x89PNG\r\n\x1a\nnot a PNG", png[: len(png) // 2], jpeg[:-15]]:
        with pytest.raises(ReferenceAnalysisError) as error:
            analyze_reference(data)
        assert error.value.code == "INVALID_REFERENCE_IMAGE"


def test_paths_are_not_input_and_calls_are_isolated(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    with pytest.raises(TypeError, match="encoded image bytes"):
        analyze_reference("../private.png")

    first_data = _encode(_stripes())
    second_data = _encode(_stripes(colors=[(i, i, i) for i in range(90, 150, 10)]))
    first = analyze_reference(first_data)
    second = analyze_reference(second_data)
    assert second["reference_id"] != first["reference_id"]
    assert second["contrast"]["aa_pairs"] == second["contrast"]["aaa_pairs"] == []
    assert analyze_reference(first_data) == first
    assert list(tmp_path.iterdir()) == []


def test_contrast_thresholds_and_spatial_distributions() -> None:
    result = analyze_reference(_encode(_stripes()))
    palette = {item["hex"]: item["rgb"] for item in result["palette"]}
    contrast = result["contrast"]
    for label, threshold in [("aa_pairs", 4.5), ("aaa_pairs", 7.0)]:
        expected = {
            (bg, fg) for bg in palette for fg in palette
            if bg != fg and contrast_ratio(palette[bg], palette[fg]) >= threshold
        }
        assert {(pair["bg_hex"], pair["fg_hex"]) for pair in contrast[label]} == expected
    assert contrast["max_ratio"] == contrast["best_pair"]["ratio"]

    visual = result["visual"]
    assert 0 < visual["edge_density"] < 1
    assert visual["axis_aligned_edge_fraction"] == 1.0
    assert visual["top_bottom_symmetry"] == 1.0
    assert 0 < visual["focal_point"]["x"] < 1
    for cell in visual["spatial_cells"]:
        assert len(cell["palette_shares"]) == 5
        assert sum(cell["palette_shares"]) == pytest.approx(1)
