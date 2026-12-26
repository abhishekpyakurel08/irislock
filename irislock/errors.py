"""Errors intended to be shown to IrisLock users."""


class IrisLockError(Exception):
    """Base class for expected application errors."""


class ConfigurationError(IrisLockError):
    """Raised when local IrisLock settings are invalid or inaccessible."""


class CameraError(IrisLockError):
    """Raised when a camera cannot be opened or read."""


class FaceDetectionError(IrisLockError):
    """Raised when face detection cannot process a camera frame."""


class EnrollmentError(IrisLockError):
    """Raised when an enrollment cannot be completed."""


class RecognitionError(IrisLockError):
    """Raised when stored templates cannot be used for recognition."""


class StorageError(IrisLockError):
    """Raised when private biometric storage cannot be accessed safely."""
