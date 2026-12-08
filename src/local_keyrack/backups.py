"""encrypted vault backup and restoration operations."""

from __future__ import annotations

import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path

from . import Vault

BACKUP_EXTENSION = ".lpvbackup"
BACKUP_MINIMUM_CIPHERTEXT_SIZE = 16


class BackupError(Exception):
    """base exception for backup operations."""


class BackupValidationError(BackupError):
    """raised when a backup is invalid or cannot be authenticated."""


class BackupStorageError(BackupError):
    """raised when a backup cannot be created or restored."""


def _validate_database(path: Path) -> None:
    if not path.is_file():
        raise BackupValidationError("backup file does not exist")

    try:
        with closing(
            sqlite3.connect(str(path), timeout=10)
        ) as connection:
            integrity = connection.execute(
                "PRAGMA integrity_check"
            ).fetchone()

            if integrity is None or integrity[0] != "ok":
                raise BackupValidationError(
                    "backup database integrity check failed"
                )

            row = connection.execute(
                """
                SELECT format_version, kdf_algorithm,
                       kdf_memory_kib, kdf_time_cost,
                       kdf_parallelism, salt, nonce, ciphertext
                FROM vault_blob
                WHERE id = 1
                """
            ).fetchone()

            if row is None:
                raise BackupValidationError(
                    "backup has no encrypted vault payload"
                )

            if (
                len(bytes(row[5])) != 16
                or len(bytes(row[6])) != 12
                or len(bytes(row[7])) < BACKUP_MINIMUM_CIPHERTEXT_SIZE
            ):
                raise BackupValidationError(
                    "backup cryptographic data is invalid"
                )

    except BackupValidationError:
        raise
    except (sqlite3.Error, TypeError, ValueError, IndexError) as exc:
        raise BackupValidationError(
            "backup database is damaged or unsupported"
        ) from exc


def _create_snapshot(
    source_path: Path,
    destination_path: Path,
) -> None:
    source_connection = None
    destination_connection = None

    try:
        source_connection = sqlite3.connect(
            str(source_path),
            timeout=10,
        )

        destination_connection = sqlite3.connect(
            str(destination_path),
            timeout=10,
        )

        source_connection.backup(destination_connection)
        destination_connection.commit()

    except sqlite3.Error as exc:
        raise BackupStorageError(
            "database snapshot could not be created"
        ) from exc

    finally:
        if destination_connection is not None:
            destination_connection.close()

        if source_connection is not None:
            source_connection.close()


def _create_temporary_path(parent: Path) -> Path:
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=".local-keyrack-",
        suffix=".tmp",
        dir=parent,
    )

    os.close(descriptor)

    return Path(temporary_name)


def _sync_file(path: Path) -> None:
    try:
        with path.open("rb+") as file:
            file.flush()
            os.fsync(file.fileno())

    except OSError as exc:
        raise BackupStorageError(
            "backup file could not be synchronized"
        ) from exc


def _publish_without_overwrite(
    temporary_path: Path,
    destination: Path,
) -> None:
    try:
        os.link(
            temporary_path,
            destination,
        )

    except FileExistsError as exc:
        raise BackupValidationError(
            "destination already exists"
        ) from exc

    except OSError as exc:
        raise BackupStorageError(
            "backup could not be published safely"
        ) from exc

    try:
        temporary_path.unlink()

    except OSError as exc:
        raise BackupStorageError(
            "temporary backup link could not be removed"
        ) from exc


def create_backup(
    vault_path: str | Path,
    backup_path: str | Path,
) -> Path:
    source = Path(vault_path).expanduser().resolve()
    destination = Path(backup_path).expanduser().resolve()

    if source == destination:
        raise BackupValidationError(
            "source and backup paths must be different"
        )

    if not source.is_file():
        raise BackupValidationError(
            "source vault does not exist"
        )

    if destination.suffix.lower() != BACKUP_EXTENSION:
        raise BackupValidationError(
            "backup must use the .lpvbackup extension"
        )

    if destination.exists():
        raise BackupValidationError(
            "backup destination already exists"
        )

    if not destination.parent.is_dir():
        raise BackupValidationError(
            "backup destination folder does not exist"
        )

    _validate_database(source)

    temporary_path = _create_temporary_path(
        destination.parent
    )

    try:
        _create_snapshot(
            source,
            temporary_path,
        )

        _validate_database(temporary_path)
        _sync_file(temporary_path)

        _publish_without_overwrite(
            temporary_path,
            destination,
        )

        return destination

    except BackupError:
        raise

    except OSError as exc:
        raise BackupStorageError(
            "backup file could not be saved"
        ) from exc

    finally:
        temporary_path.unlink(missing_ok=True)


def verify_backup(
    backup_path: str | Path,
    master_password: str,
) -> bool:
    path = Path(backup_path).expanduser().resolve()

    _validate_database(path)

    session = None

    try:
        session = Vault.open(
            path,
            master_password,
        )

        return True

    except Exception as exc:
        raise BackupValidationError(
            "backup authentication failed"
        ) from exc

    finally:
        if session is not None:
            session.close()


def restore_backup(
    backup_path: str | Path,
    vault_path: str | Path,
    master_password: str,
) -> Path:
    backup = Path(backup_path).expanduser().resolve()
    destination = Path(vault_path).expanduser().resolve()

    if backup == destination:
        raise BackupValidationError(
            "backup and destination paths must be different"
        )

    if not backup.is_file():
        raise BackupValidationError(
            "backup file does not exist"
        )

    if destination.exists():
        raise BackupValidationError(
            "restore destination already exists"
        )

    if not destination.parent.is_dir():
        raise BackupStorageError(
            "destination folder does not exist"
        )

    verify_backup(
        backup,
        master_password,
    )

    temporary_path = _create_temporary_path(
        destination.parent
    )

    try:
        _create_snapshot(
            backup,
            temporary_path,
        )

        _validate_database(temporary_path)
        _sync_file(temporary_path)

        verify_backup(
            temporary_path,
            master_password,
        )

        _publish_without_overwrite(
            temporary_path,
            destination,
        )

        return destination

    except BackupError:
        raise

    except OSError as exc:
        raise BackupStorageError(
            "vault backup could not be restored"
        ) from exc

    finally:
        temporary_path.unlink(missing_ok=True)