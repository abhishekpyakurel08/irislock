import pytest

pytest.importorskip("cv2")
np = pytest.importorskip("numpy")

from irislock.database import BiometricStore
from irislock.enrollment import enroll_user, validate_username
from irislock.errors import EnrollmentError


class FakeDetector:
    def detect(self, frame):
        return [(0, 0, frame.shape[1], frame.shape[0])]


class FakeCamera:
    def read(self):
        return np.full((128, 128, 3), 100, dtype=np.uint8)


def test_username_validation_rejects_path_traversal() -> None:
    with pytest.raises(EnrollmentError, match="Usernames must"):
        validate_username("../outside")


def test_enrollment_stores_only_a_model_template(monkeypatch, tmp_path) -> None:
    import irislock.enrollment as enrollment

    monkeypatch.setattr(enrollment, "FaceDetector", FakeDetector)
    monkeypatch.setattr(enrollment.time, "sleep", lambda _: None)
    store = BiometricStore(tmp_path / "private-data")

    enroll_user("alice", FakeCamera(), store, 3)

    template = store.load_templates()[0]
    assert template.username == "alice"
    assert template.sample_count == 3
    assert template.model != np.full((128, 128, 3), 100, dtype=np.uint8).tobytes()


def test_failed_reenrollment_preserves_existing_template(monkeypatch, tmp_path) -> None:
    import irislock.enrollment as enrollment

    monkeypatch.setattr(enrollment, "FaceDetector", FakeDetector)

    def fail_capture(*args, **kwargs):
        raise EnrollmentError("camera failed")

    monkeypatch.setattr(enrollment, "capture_face_samples", fail_capture)
    store = BiometricStore(tmp_path / "private-data")
    store.save_template("alice", b"previous-template", 4)

    with pytest.raises(EnrollmentError, match="camera failed"):
        enrollment.enroll_user("alice", FakeCamera(), store, 3)

    assert store.load_templates()[0].model == b"previous-template"
