import io

from PIL import Image

from backend.services.image_validation import ImageValidationError, validate_upload
from backend.services.metadata_extraction import extract_metadata
from backend.utils.file_utils import sanitize_filename, unique_stored_filename


def test_sanitize_filename_strips_path_and_bad_chars():
    assert sanitize_filename("../../etc/passwd.jpg") == "passwd.jpg"
    assert sanitize_filename("my photo!@#.png") == "my_photo___.png"


def test_unique_stored_filename_keeps_extension():
    name = unique_stored_filename("photo.PNG")
    assert name.endswith(".png") or name.endswith(".PNG".lower())


def test_validate_upload_accepts_real_image(sample_image_bytes):
    img = validate_upload("test.jpg", sample_image_bytes)
    assert img.size == (128, 128)


def test_validate_upload_rejects_non_image_bytes():
    try:
        validate_upload("fake.jpg", b"not an image at all")
        assert False, "should have raised"
    except ImageValidationError:
        pass


def test_validate_upload_rejects_bad_extension(sample_image_bytes):
    try:
        validate_upload("virus.exe", sample_image_bytes)
        assert False, "should have raised"
    except ImageValidationError:
        pass


def test_extract_metadata_returns_expected_fields(sample_image, sample_image_bytes):
    meta = extract_metadata(sample_image, sample_image_bytes, len(sample_image_bytes))
    assert meta.width == 128
    assert meta.height == 128
    assert meta.entropy is not None
