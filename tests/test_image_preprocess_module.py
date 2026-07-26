import random
from io import BytesIO

import pytest

from qq_hermes_bridge import image_preprocess, media, media_fetch

PIL = pytest.importorskip("PIL")
from PIL import Image, ImageDraw


def fetched(content: bytes, content_type: str) -> media_fetch.MediaFetchResult:
    return media_fetch.MediaFetchResult(
        ref=media.MediaRef(index=0, type="image", file_id="private-file", url="https://private.example/image"),
        status="ok",
        content=content,
        content_type=content_type,
    )


def encoded_image(
    image: Image.Image,
    format_name: str,
    **kwargs,
) -> bytes:
    output = BytesIO()
    image.save(output, format=format_name, **kwargs)
    return output.getvalue()


@pytest.mark.parametrize(
    ("format_name", "content_type"),
    (("JPEG", "image/jpeg"), ("PNG", "image/png")),
)
def test_safe_static_image_passes_through_byte_identically(format_name, content_type):
    image = Image.new("RGB", (80, 60), "white")
    content = encoded_image(image, format_name)

    result = image_preprocess.prepare_image(fetched(content, content_type))

    assert result.status == "ok"
    assert result.content == content
    assert result.content_type == content_type
    assert result.source_sha256 == result.normalized_sha256
    assert result.reencoded is False
    assert result.resized is False


def test_exif_orientation_is_applied_and_reencoded():
    image = Image.new("RGB", (40, 20), "white")
    exif = Image.Exif()
    exif[274] = 6
    content = encoded_image(image, "JPEG", exif=exif)

    result = image_preprocess.prepare_image(fetched(content, "image/jpeg"))

    assert result.status == "ok"
    assert (result.source_width, result.source_height) == (40, 20)
    assert (result.width, result.height) == (20, 40)
    assert result.reencoded is True
    assert result.normalized_sha256 != result.source_sha256


def test_animated_gif_selects_first_frame_and_returns_static_output():
    first = Image.new("RGB", (30, 20), "red")
    second = Image.new("RGB", (30, 20), "blue")
    content = encoded_image(first, "GIF", save_all=True, append_images=[second], duration=100, loop=0)

    result = image_preprocess.prepare_image(fetched(content, "image/gif"))

    assert result.status == "ok"
    assert result.animated is True
    assert result.frame_count == 2
    assert result.reencoded is True
    assert result.content_type in {"image/png", "image/jpeg"}
    with Image.open(BytesIO(result.content)) as normalized:
        assert int(getattr(normalized, "n_frames", 1)) == 1


def test_input_pixel_limit_rejects_before_returning_content():
    image = Image.new("RGB", (20, 20), "white")
    content = encoded_image(image, "PNG")

    result = image_preprocess.prepare_image(
        fetched(content, "image/png"),
        image_preprocess.ImagePreprocessConfig(
            max_input_pixels=100,
            max_output_pixels=100,
            max_dimension=100,
            max_output_bytes=4096,
        ),
    )

    assert result.status == "error"
    assert result.error == "input_pixels_exceeded"
    assert result.content == b""


def test_oversized_image_is_resized_within_every_output_bound():
    image = Image.effect_noise((500, 300), 60).convert("RGB")
    content = encoded_image(image, "PNG")

    result = image_preprocess.prepare_image(
        fetched(content, "image/png"),
        image_preprocess.ImagePreprocessConfig(
            max_input_pixels=200_000,
            max_output_pixels=20_000,
            max_dimension=180,
            max_output_bytes=20_000,
            jpeg_quality=85,
        ),
    )

    assert result.status == "ok"
    assert result.width * result.height <= 20_000
    assert max(result.width, result.height) <= 180
    assert len(result.content) <= 20_000
    assert result.resized is True
    assert result.reencoded is True


def test_expanded_compressed_input_normalizes_within_existing_output_bounds():
    size = 3000
    pixels = random.Random(20260726).randbytes(size * size * 3)
    image = Image.frombytes("RGB", (size, size), pixels)
    content = encoded_image(image, "JPEG", quality=96, subsampling=1)

    assert 6 * 1024 * 1024 < len(content) <= 16 * 1024 * 1024

    result = image_preprocess.prepare_image(fetched(content, "image/jpeg"))

    assert result.status == "ok"
    assert result.source_bytes == len(content)
    assert result.width * result.height <= 8_000_000
    assert result.output_bytes <= 4 * 1024 * 1024
    assert result.resized is True
    assert result.reencoded is True


@pytest.mark.parametrize("content", (b"not-an-image", b""))
def test_corrupt_or_empty_image_returns_fixed_content_safe_failure(content):
    result = image_preprocess.prepare_image(fetched(content, "image/png"))

    assert result.status == "error"
    assert result.error in {"empty_image", "unsupported_image", "decode_error"}
    assert "not-an-image" not in repr(result)
    assert "private.example" not in repr(result)
    assert "private-file" not in repr(result)


def test_claimed_content_type_mismatch_forces_canonical_reencoding():
    image = Image.new("RGB", (60, 40), "white")
    content = encoded_image(image, "PNG")

    result = image_preprocess.prepare_image(fetched(content, "image/jpeg"))

    assert result.status == "ok"
    assert result.reencoded is True
    assert result.content_type in {"image/png", "image/jpeg"}


def test_config_and_pillow_unavailability_fail_safely(monkeypatch):
    config = image_preprocess.ImagePreprocessConfig(
        max_input_pixels="invalid",
        max_output_pixels=float("inf"),
        max_dimension=-1,
        max_output_bytes=0,
        jpeg_quality=999,
    )
    assert config.max_input_pixels == 24_000_000
    assert config.max_output_pixels == 8_000_000
    assert config.max_dimension == 16
    assert config.max_output_bytes == 1024
    assert config.jpeg_quality == 95

    image = Image.new("RGB", (10, 10), "white")
    content = encoded_image(image, "PNG")
    monkeypatch.setattr(image_preprocess, "Image", None)

    result = image_preprocess.prepare_image(fetched(content, "image/png"))

    assert result.status == "error"
    assert result.error == "preprocess_unavailable"


def test_prepared_image_repr_hides_bytes_hash_and_reference():
    image = Image.new("RGB", (20, 20), "white")
    content = encoded_image(image, "PNG")

    result = image_preprocess.prepare_image(fetched(content, "image/png"))
    rendered = repr(result)

    assert result.status == "ok"
    assert result.source_sha256 not in rendered
    assert result.normalized_sha256 not in rendered
    assert "private.example" not in rendered
    assert "private-file" not in rendered
