"""Explicit, in-memory face enrollment."""

import re
import time
from collections.abc import Callable

import numpy as np

from .camera import Camera
from .database import BiometricStore
from .errors import EnrollmentError
from .face_detection import FaceDetector, normalize_face
from .face_recognition import create_template

USERNAME_PATTERN = re.compile(r"[A-Za-z0-9_.-]{1,64}\Z")


def validate_username(username: str) -> str:
    if not USERNAME_PATTERN.fullmatch(username):
        raise EnrollmentError(
            "Usernames must be 1-64 characters and contain only letters, "
            "numbers, dots, underscores, or hyphens."
        )
    return username


def capture_face_samples(
    camera: Camera,
    detector: FaceDetector,
    sample_count: int,
    progress: Callable[[int, int], None] | None = None,
    interval: float = 0.75,
) -> list[np.ndarray]:
    """Capture exactly one face per sample; never write camera frames to disk."""
    if not 3 <= sample_count <= 30:
        raise EnrollmentError("Choose between 3 and 30 enrollment samples.")
    faces: list[np.ndarray] = []
    for index in range(sample_count):
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            frame = camera.read()
            boxes = detector.detect(frame)
            if len(boxes) != 1:
                time.sleep(0.1)
                continue
            face = normalize_face(frame, boxes[0])
            faces.append(face)
            if progress is not None:
                progress(index + 1, sample_count)
            break
        else:
            raise EnrollmentError(
                "Could not capture a single clear face within 20 seconds. "
                "Check lighting and ensure only one person is in view."
            )
        if index + 1 < sample_count:
            time.sleep(interval)
    return faces


def enroll_user(
    username: str,
    camera: Camera,
    store: BiometricStore,
    sample_count: int,
    progress: Callable[[int, int], None] | None = None,
) -> None:
    """Capture samples and replace the template only after successful training."""
    validate_username(username)
    store.prepare()
    detector = FaceDetector()
    faces = capture_face_samples(camera, detector, sample_count, progress)
    model = create_template(faces, store.directory)
    store.save_template(username, model, len(faces))
