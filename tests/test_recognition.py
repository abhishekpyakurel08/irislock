import pytest

cv2 = pytest.importorskip("cv2")
np = pytest.importorskip("numpy")

from irislock.database import UserTemplate
from irislock.face_recognition import (
    create_template,
    load_template,
    recognize_face,
)


def test_known_template_matches_and_unknown_face_is_rejected(tmp_path) -> None:
    enrolled_face = np.random.default_rng(42).integers(
        0,
        256,
        size=(128, 128),
        dtype=np.uint8,
    )
    model_bytes = create_template(
        [enrolled_face.copy(), enrolled_face.copy(), enrolled_face.copy()],
        tmp_path,
    )
    stored = UserTemplate("alice", model_bytes, 3, "2026-01-01T00:00:00Z")
    model = load_template(stored, tmp_path)

    known = recognize_face(enrolled_face, {"alice": model}, threshold=1.0)
    unknown_face = np.zeros((128, 128), dtype=np.uint8)
    unknown = recognize_face(unknown_face, {"alice": model}, threshold=1.0)

    assert known.username == "alice"
    assert unknown.username is None
    assert unknown.distance is not None
