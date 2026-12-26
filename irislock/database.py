"""Private SQLite storage for per-user face-recognition templates."""

import os
import sqlite3
import stat
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from .errors import StorageError


@dataclass(frozen=True)
class UserTemplate:
    username: str
    model: bytes
    sample_count: int
    enrolled_at: str


@dataclass(frozen=True)
class UserInfo:
    username: str
    sample_count: int
    enrolled_at: str


class BiometricStore:
    """SQLite store with owner-only data-directory and database permissions."""

    def __init__(self, directory: Path) -> None:
        self.directory = Path(directory)
        self.path = self.directory / "biometrics.sqlite3"

    def prepare(self) -> None:
        self._secure_directory()
        self._secure_database_file()
        with self._connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS face_templates (
                    username TEXT PRIMARY KEY,
                    model BLOB NOT NULL,
                    sample_count INTEGER NOT NULL CHECK (sample_count >= 1),
                    enrolled_at TEXT NOT NULL
                )
                """
            )

    def _secure_directory(self) -> None:
        if self.directory.is_symlink():
            raise StorageError("Biometric data directory must not be a symbolic link.")
        try:
            self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
            info = self.directory.stat()
            if not stat.S_ISDIR(info.st_mode):
                raise StorageError("Biometric data path is not a directory.")
            if info.st_uid != os.getuid():
                raise StorageError(
                    f"Biometric data directory is owned by uid {info.st_uid}, "
                    f"not the current uid {os.getuid()}."
                )
            self.directory.chmod(0o700)
        except OSError as exc:
            raise StorageError(
                f"Cannot secure biometric data directory {self.directory}: {exc}"
            ) from exc

    def _secure_database_file(self) -> None:
        try:
            try:
                file_info = self.path.lstat()
            except FileNotFoundError:
                flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
                if hasattr(os, "O_NOFOLLOW"):
                    flags |= os.O_NOFOLLOW
                try:
                    descriptor = os.open(self.path, flags, 0o600)
                except FileExistsError:
                    file_info = self.path.lstat()
                else:
                    os.close(descriptor)
                    return
            if not stat.S_ISREG(file_info.st_mode):
                raise StorageError("Biometric database must be a regular file.")
            if file_info.st_uid != os.getuid():
                raise StorageError(
                    f"Biometric database is owned by uid {file_info.st_uid}, "
                    f"not the current uid {os.getuid()}."
                )
            if stat.S_IMODE(file_info.st_mode) & 0o077:
                raise StorageError(
                    "Biometric database permissions are too broad; "
                    "restrict it to the current user (mode 0600)."
                )
        except OSError as exc:
            raise StorageError(f"Cannot secure biometric database {self.path}: {exc}") from exc

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection: sqlite3.Connection | None = None
        try:
            connection = sqlite3.connect(self.path, timeout=5.0)
            connection.execute("PRAGMA journal_mode = DELETE")
            connection.execute("PRAGMA synchronous = FULL")
            os.chmod(self.path, 0o600)
        except (OSError, sqlite3.Error) as exc:
            if connection is not None:
                connection.close()
            raise StorageError(f"Cannot open biometric database: {exc}") from exc
        try:
            yield connection
            connection.commit()
        except sqlite3.Error as exc:
            connection.rollback()
            raise StorageError(f"Biometric database operation failed: {exc}") from exc
        finally:
            connection.close()

    def save_template(
        self,
        username: str,
        model: bytes,
        sample_count: int,
    ) -> None:
        self.prepare()
        with self._connection() as connection:
            connection.execute(
                """
                INSERT INTO face_templates (username, model, sample_count, enrolled_at)
                VALUES (?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                ON CONFLICT(username) DO UPDATE SET
                    model = excluded.model,
                    sample_count = excluded.sample_count,
                    enrolled_at = excluded.enrolled_at
                """,
                (username, sqlite3.Binary(model), sample_count),
            )

    def list_users(self) -> list[UserInfo]:
        self.prepare()
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT username, sample_count, enrolled_at
                FROM face_templates ORDER BY username COLLATE NOCASE
                """
            ).fetchall()
        return [UserInfo(*row) for row in rows]

    def load_templates(self) -> list[UserTemplate]:
        self.prepare()
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT username, model, sample_count, enrolled_at
                FROM face_templates ORDER BY username COLLATE NOCASE
                """
            ).fetchall()
        return [
            UserTemplate(
                username=row[0],
                model=bytes(row[1]),
                sample_count=row[2],
                enrolled_at=row[3],
            )
            for row in rows
        ]

    def remove_user(self, username: str) -> bool:
        self.prepare()
        with self._connection() as connection:
            cursor = connection.execute(
                "DELETE FROM face_templates WHERE username = ?", (username,)
            )
        return cursor.rowcount > 0
