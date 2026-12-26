import pytest

pytest.importorskip("cv2")
np = pytest.importorskip("numpy")

from irislock.errors import FaceDetectionError
from irislock.face_detection import FaceDetector, extract_single_face


def test_face_detector_handles_a_frame_with_no_face() -> None:
    detector = FaceDetector()

    assert detector.detect(np.zeros((240, 320, 3), dtype=np.uint8)) == []


def test_single_face_extraction_rejects_unknown_or_multiple_faces() -> None:
    detector = FaceDetector()
    frame = np.zeros((240, 320, 3), dtype=np.uint8)

    with pytest.raises(FaceDetectionError, match="exactly one visible face"):
        extract_single_face(frame, detector)
