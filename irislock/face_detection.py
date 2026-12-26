"""OpenCV Haar face detection and normalized face crops."""

from pathlib import Path

import cv2
import numpy as np

from .errors import FaceDetectionError

FaceBox = tuple[int, int, int, int]
FACE_SIZE = (128, 128)


class FaceDetector:
    """Detect frontal faces using OpenCV's bundled Haar cascade."""

    def __init__(self, cascade_path: str | Path | None = None) -> None:
        path = (
            Path(cascade_path)
            if cascade_path is not None
            else Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
        )
        try:
            self._cascade = cv2.CascadeClassifier(str(path))
        except cv2.error as exc:
            raise FaceDetectionError(f"Could not initialize face detector: {exc}") from exc
        if self._cascade.empty():
            raise FaceDetectionError(f"Could not load face detector: {path}")

    def detect(self, frame: np.ndarray) -> list[FaceBox]:
        if frame.size == 0 or frame.ndim not in (2, 3):
            raise FaceDetectionError("Camera returned an invalid image frame.")
        if frame.ndim == 3 and frame.shape[2] not in (3, 4):
            raise FaceDetectionError("Camera returned an unsupported image format.")
        try:
            if frame.ndim == 2:
                gray = frame
            elif frame.shape[2] == 4:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGRA2GRAY)
            else:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            boxes = self._cascade.detectMultiScale(
                gray,
                scaleFactor=1.1,
                minNeighbors=5,
                minSize=(64, 64),
            )
        except cv2.error as exc:
            raise FaceDetectionError("OpenCV could not process the camera frame.") from exc
        return [
            (int(x), int(y), int(width), int(height))
            for x, y, width, height in boxes
        ]


def normalize_face(frame: np.ndarray, box: FaceBox) -> np.ndarray:
    """Return a normalized grayscale crop suitable for LBPH templates."""
    if frame.size == 0:
        raise FaceDetectionError("Cannot create a face crop from an empty frame.")
    x, y, width, height = box
    if min(x, y, width, height) < 0 or width == 0 or height == 0:
        raise FaceDetectionError("The face detector returned an invalid face region.")
    try:
        if frame.ndim == 2:
            gray = frame
        elif frame.ndim == 3 and frame.shape[2] == 4:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGRA2GRAY)
        elif frame.ndim == 3 and frame.shape[2] == 3:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        else:
            raise FaceDetectionError("Camera returned an unsupported image format.")
        crop = gray[y : y + height, x : x + width]
        if crop.size == 0:
            raise FaceDetectionError("The detected face region is outside the image.")
        resized = cv2.resize(crop, FACE_SIZE, interpolation=cv2.INTER_AREA)
        return cv2.equalizeHist(resized)
    except FaceDetectionError:
        raise
    except cv2.error as exc:
        raise FaceDetectionError("OpenCV could not normalize the face region.") from exc


def extract_single_face(frame: np.ndarray, detector: FaceDetector) -> np.ndarray:
    """Require exactly one detected face and return its normalized crop."""
    faces = detector.detect(frame)
    if len(faces) != 1:
        raise FaceDetectionError(
            "Expected exactly one visible face; "
            f"detected {len(faces)}. Face samples were not saved."
        )
    return normalize_face(frame, faces[0])
