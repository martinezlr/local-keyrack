"""sqlite storage for authenticated encrypted vault payloads."""

from __future__ import annotations

import os
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path


class StorageError(Exception):
    """base exception for vault storage failures."""


class StorageReadError(StorageError):
    """raised when a vault database cannot be read."""


class StorageWriteError(StorageError):
    """raised when a vault database cannot be updated."""


@dataclass(frozen=True)
class EncryptedVaultRecord:
    format_version: int
    kdf_algorithm: str
    kdf_memory_kib: int
    kdf_time_cost: int
    kdf_parallelism: int
    salt: bytes
    nonce: bytes
    ciphertext: bytes


class SQLiteVaultStore:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path).expanduser().resolve()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=10)
        connection.execute("PRAGMA journal_mode=DELETE")
        connection.execute("PRAGMA synchronous=FULL")
        connection.execute("PRAGMA secure_delete=ON")
        connection.execute("PRAGMA temp_store=MEMORY")
        return connection

    @staticmethod
    def _create_schema(connection: sqlite3.Connection) -> None:
        connection.execute(
            """
            CREATE TABLE vault_blob (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                format_version INTEGER NOT NULL,
                kdf_algorithm TEXT NOT NULL,
                kdf_memory_kib INTEGER NOT NULL,
                kdf_time_cost INTEGER NOT NULL,
                kdf_parallelism INTEGER NOT NULL,
                salt BLOB NOT NULL,
                nonce BLOB NOT NULL,
                ciphertext BLOB NOT NULL
            )
            """
        )
        connection.execute("PRAGMA user_version=1")
        connection.execute("PRAGMA application_id=1280720209")

    @staticmethod
    def _record_values(record: EncryptedVaultRecord) -> tuple[object, ...]:
        return (
            record.format_version,
            record.kdf_algorithm,
            record.kdf_memory_kib,
            record.kdf_time_cost,
            record.kdf_parallelism,
            sqlite3.Binary(record.salt),
            sqlite3.Binary(record.nonce),
            sqlite3.Binary(record.ciphertext),
        )

    def create(self, record: EncryptedVaultRecord) -> None:
        if not self.path.parent.exists():
            raise StorageWriteError("vault folder does not exist")

        try:
            descriptor = os.open(
                self.path,
                os.O_CREAT | os.O_EXCL | os.O_WRONLY,
                0o600,
            )
            os.close(descriptor)
        except FileExistsError as exc:
            raise StorageWriteError("vault file already exists") from exc
        except OSError as exc:
            raise StorageWriteError("vault file could not be created") from exc

        try:
            with closing(self._connect()) as connection:
                connection.execute("BEGIN IMMEDIATE")
                self._create_schema(connection)

                connection.execute(
                    """
                    INSERT INTO vault_blob (
                        id, format_version, kdf_algorithm, kdf_memory_kib,
                        kdf_time_cost, kdf_parallelism, salt, nonce, ciphertext
                    ) VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    self._record_values(record),
                )

                connection.commit()

        except (sqlite3.Error, OSError) as exc:
            self._remove_database_files()
            raise StorageWriteError(
                "vault database could not be initialized"
            ) from exc

    def read(self) -> EncryptedVaultRecord:
        if not self.path.is_file():
            raise StorageReadError("vault file does not exist")

        try:
            with closing(self._connect()) as connection:
                row = connection.execute(
                    """
                    SELECT format_version, kdf_algorithm, kdf_memory_kib,
                           kdf_time_cost, kdf_parallelism, salt, nonce, ciphertext
                    FROM vault_blob
                    WHERE id = 1
                    """
                ).fetchone()

        except sqlite3.Error as exc:
            raise StorageReadError(
                "vault database could not be read"
            ) from exc

        if row is None:
            raise StorageReadError(
                "vault database has no encrypted payload"
            )

        try:
            return EncryptedVaultRecord(
                format_version=int(row[0]),
                kdf_algorithm=str(row[1]),
                kdf_memory_kib=int(row[2]),
                kdf_time_cost=int(row[3]),
                kdf_parallelism=int(row[4]),
                salt=bytes(row[5]),
                nonce=bytes(row[6]),
                ciphertext=bytes(row[7]),
            )
        except (TypeError, ValueError, IndexError) as exc:
            raise StorageReadError(
                "vault metadata is invalid"
            ) from exc

    def write(self, record: EncryptedVaultRecord) -> None:
        try:
            with closing(self._connect()) as connection:
                connection.execute("BEGIN IMMEDIATE")

                cursor = connection.execute(
                    """
                    UPDATE vault_blob
                    SET format_version = ?,
                        kdf_algorithm = ?,
                        kdf_memory_kib = ?,
                        kdf_time_cost = ?,
                        kdf_parallelism = ?,
                        salt = ?,
                        nonce = ?,
                        ciphertext = ?
                    WHERE id = 1
                    """,
                    self._record_values(record),
                )

                if cursor.rowcount != 1:
                    connection.rollback()
                    raise StorageWriteError(
                        "vault payload could not be updated"
                    )

                connection.commit()

        except StorageWriteError:
            raise
        except sqlite3.Error as exc:
            raise StorageWriteError(
                "vault database could not be updated"
            ) from exc

    def _remove_database_files(self) -> None:
        for candidate in (
            self.path,
            Path(f"{self.path}-journal"),
            Path(f"{self.path}-wal"),
            Path(f"{self.path}-shm"),
        ):
            try:
                candidate.unlink(missing_ok=True)
            except OSError:
                pass