"""vault lifecycle and credential operations."""

from __future__ import annotations

import json
import uuid
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidTag

from .crypto import (
    DEFAULT_KDF_PARAMETERS,
    FORMAT_VERSION,
    KDFParameters,
    build_aad,
    create_nonce,
    create_salt,
    decrypt_payload,
    derive_key,
    encrypt_payload,
)
from .storage import (
    EncryptedVaultRecord,
    SQLiteVaultStore,
    StorageError,
    StorageReadError,
)

MASTER_PASSWORD_MIN_LENGTH = 12
PAYLOAD_SCHEMA_VERSION = 1

ENTRY_FIELDS = {
    "service",
    "username",
    "password",
    "url",
    "notes",
    "category",
    "tags",
}


class VaultError(Exception):
    """base exception for vault operations."""


class VaultExistsError(VaultError):
    """raised when a vault already exists."""


class VaultFormatError(VaultError):
    """raised when a vault has an unsupported or damaged format."""


class VaultUnlockError(VaultError):
    """raised when the password is wrong or authentication fails."""


class VaultLockedError(VaultError):
    """raised when an operation is attempted on a locked vault."""


class VaultValidationError(VaultError):
    """raised when vault data does not meet validation rules."""


class VaultStorageError(VaultError):
    """raised when a storage operation cannot be confirmed."""


def _validate_new_master_password(password: str) -> None:
    if not isinstance(password, str):
        raise VaultValidationError("master password must be text")

    if not password.strip() or len(password) < MASTER_PASSWORD_MIN_LENGTH:
        raise VaultValidationError(
            f"master password must contain at least {MASTER_PASSWORD_MIN_LENGTH} characters"
        )


def _new_document() -> dict[str, Any]:
    return {
        "schema_version": PAYLOAD_SCHEMA_VERSION,
        "entries": [],
    }


def _validate_document(document: Any) -> None:
    if not isinstance(document, dict):
        raise VaultFormatError("vault payload is not an object")

    if document.get("schema_version") != PAYLOAD_SCHEMA_VERSION:
        raise VaultFormatError("unsupported vault data version")

    if not isinstance(document.get("entries"), list):
        raise VaultFormatError("vault entries are invalid")

    seen_ids: set[str] = set()

    for entry in document["entries"]:
        if not isinstance(entry, dict):
            raise VaultFormatError("vault entry is invalid")

        if not isinstance(entry.get("id"), str) or not entry["id"]:
            raise VaultFormatError("vault entry identifier is invalid")

        if entry["id"] in seen_ids:
            raise VaultFormatError(
                "vault contains duplicate entry identifiers"
            )

        seen_ids.add(entry["id"])

        for field in ENTRY_FIELDS - {"tags"}:
            if not isinstance(entry.get(field), str):
                raise VaultFormatError("vault entry fields are invalid")

        if not isinstance(entry.get("tags"), list) or not all(
            isinstance(tag, str) for tag in entry["tags"]
        ):
            raise VaultFormatError("vault entry tags are invalid")

        if not isinstance(entry.get("created_at"), str) or not isinstance(
            entry.get("updated_at"), str
        ):
            raise VaultFormatError("vault entry dates are invalid")


def _parameters_from_record(
    record: EncryptedVaultRecord,
) -> KDFParameters:
    if record.format_version != FORMAT_VERSION:
        raise VaultFormatError("unsupported vault format version")

    parameters = KDFParameters(
        algorithm=record.kdf_algorithm,
        memory_cost_kib=record.kdf_memory_kib,
        time_cost=record.kdf_time_cost,
        parallelism=record.kdf_parallelism,
    )

    try:
        parameters.validate()
    except ValueError as exc:
        raise VaultFormatError(
            "vault key derivation parameters are invalid"
        ) from exc

    if (
        len(record.salt) != 16
        or len(record.nonce) != 12
        or len(record.ciphertext) < 16
    ):
        raise VaultFormatError(
            "vault cryptographic metadata is invalid"
        )

    return parameters


def _encrypt_document(
    document: dict[str, Any],
    key: bytes,
    salt: bytes,
    parameters: KDFParameters,
    nonce: bytes,
) -> bytes:
    serialized = json.dumps(
        document,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")

    aad = build_aad(FORMAT_VERSION, parameters, salt)

    return encrypt_payload(
        key,
        nonce,
        serialized,
        aad,
    )


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class VaultSession:
    def __init__(
        self,
        store: SQLiteVaultStore,
        key: bytes,
        record: EncryptedVaultRecord,
        document: dict[str, Any],
    ) -> None:
        self._store = store
        self._key = bytearray(key)
        self._record = record
        self._document: dict[str, Any] | None = document
        self._used_nonces = {record.nonce}

    @property
    def is_locked(self) -> bool:
        return self._document is None

    @property
    def path(self) -> Path:
        return self._store.path

    @property
    def entries(self) -> list[dict[str, Any]]:
        self._ensure_unlocked()
        return deepcopy(self._document["entries"])

    def add_entry(self, values: dict[str, Any]) -> str:
        self._ensure_unlocked()

        entry = self._normalize_entry(values)
        self._document["entries"].append(entry)

        try:
            self._save()
        except Exception:
            if self._document is not None:
                self._document["entries"].pop()
            raise

        return entry["id"]

    def update_entry(
        self,
        entry_id: str,
        values: dict[str, Any],
    ) -> None:
        self._ensure_unlocked()

        if not isinstance(values, dict) or set(values) - ENTRY_FIELDS:
            raise VaultValidationError(
                "entry contains unsupported fields"
            )

        for index, current in enumerate(self._document["entries"]):
            if current["id"] != entry_id:
                continue

            updated = deepcopy(current)

            for field, value in values.items():
                if field == "tags":
                    if not isinstance(value, list) or not all(
                        isinstance(tag, str) for tag in value
                    ):
                        raise VaultValidationError(
                            "tags must be a list of text values"
                        )

                    updated[field] = list(value)

                else:
                    if not isinstance(value, str):
                        raise VaultValidationError(
                            "entry fields must be text"
                        )

                    updated[field] = value

            if not updated["service"].strip():
                raise VaultValidationError(
                    "service name cannot be empty"
                )

            if not updated["password"]:
                raise VaultValidationError(
                    "password cannot be empty"
                )

            updated["updated_at"] = _timestamp()
            self._document["entries"][index] = updated

            try:
                self._save()
            except Exception:
                if self._document is not None:
                    self._document["entries"][index] = current
                raise

            return

        raise VaultValidationError("entry was not found")

    def delete_entry(self, entry_id: str) -> None:
        self._ensure_unlocked()

        for index, entry in enumerate(self._document["entries"]):
            if entry["id"] == entry_id:
                removed = self._document["entries"].pop(index)

                try:
                    self._save()
                except Exception:
                    if self._document is not None:
                        self._document["entries"].insert(
                            index,
                            removed,
                        )
                    raise

                return

        raise VaultValidationError("entry was not found")

    def change_master_password(
        self,
        new_password: str,
    ) -> None:
        self._ensure_unlocked()
        _validate_new_master_password(new_password)

        parameters = DEFAULT_KDF_PARAMETERS
        salt = create_salt()
        new_key = derive_key(
            new_password,
            salt,
            parameters,
        )

        nonce = create_nonce()

        ciphertext = _encrypt_document(
            self._document,
            new_key,
            salt,
            parameters,
            nonce,
        )

        new_record = EncryptedVaultRecord(
            format_version=FORMAT_VERSION,
            kdf_algorithm=parameters.algorithm,
            kdf_memory_kib=parameters.memory_cost_kib,
            kdf_time_cost=parameters.time_cost,
            kdf_parallelism=parameters.parallelism,
            salt=salt,
            nonce=nonce,
            ciphertext=ciphertext,
        )

        try:
            self._store.write(new_record)
        except StorageError as exc:
            self.close()
            raise VaultStorageError(
                "password change outcome is uncertain, reopen the vault"
            ) from exc

        self._wipe_key()
        self._key = bytearray(new_key)
        self._record = new_record
        self._used_nonces = {nonce}

    def close(self) -> None:
        if self._document is not None:
            self._clear_object(self._document)
            self._document = None

        self._wipe_key()
        self._used_nonces.clear()

    def _normalize_entry(
        self,
        values: dict[str, Any],
    ) -> dict[str, Any]:
        if not isinstance(values, dict) or set(values) - ENTRY_FIELDS:
            raise VaultValidationError(
                "entry contains unsupported fields"
            )

        normalized: dict[str, Any] = {}

        for field in ENTRY_FIELDS - {"tags"}:
            value = values.get(field, "")

            if not isinstance(value, str):
                raise VaultValidationError(
                    "entry fields must be text"
                )

            normalized[field] = value

        tags = values.get("tags", [])

        if not isinstance(tags, list) or not all(
            isinstance(tag, str) for tag in tags
        ):
            raise VaultValidationError(
                "tags must be a list of text values"
            )

        normalized["tags"] = list(tags)

        if not normalized["service"].strip():
            raise VaultValidationError(
                "service name cannot be empty"
            )

        if not normalized["password"]:
            raise VaultValidationError(
                "password cannot be empty"
            )

        now = _timestamp()

        normalized["id"] = uuid.uuid4().hex
        normalized["created_at"] = now
        normalized["updated_at"] = now

        return normalized

    def _save(self) -> None:
        self._ensure_unlocked()

        nonce = self._create_unused_nonce()
        parameters = _parameters_from_record(self._record)

        ciphertext = _encrypt_document(
            self._document,
            bytes(self._key),
            self._record.salt,
            parameters,
            nonce,
        )

        new_record = EncryptedVaultRecord(
            format_version=self._record.format_version,
            kdf_algorithm=self._record.kdf_algorithm,
            kdf_memory_kib=self._record.kdf_memory_kib,
            kdf_time_cost=self._record.kdf_time_cost,
            kdf_parallelism=self._record.kdf_parallelism,
            salt=self._record.salt,
            nonce=nonce,
            ciphertext=ciphertext,
        )

        try:
            self._store.write(new_record)
        except StorageError as exc:
            self.close()
            raise VaultStorageError(
                "save outcome is uncertain, reopen the vault before continuing"
            ) from exc

        self._record = new_record

    def _create_unused_nonce(self) -> bytes:
        nonce = create_nonce()

        while nonce in self._used_nonces:
            nonce = create_nonce()

        self._used_nonces.add(nonce)
        return nonce

    def _ensure_unlocked(self) -> None:
        if self._document is None or not self._key:
            raise VaultLockedError("vault is locked")

    def _wipe_key(self) -> None:
        for index in range(len(self._key)):
            self._key[index] = 0

        self._key.clear()

    @classmethod
    def _clear_object(cls, value: Any) -> None:
        if isinstance(value, dict):
            for key, item in list(value.items()):
                cls._clear_object(item)
                value[key] = None

            value.clear()

        elif isinstance(value, list):
            for item in value:
                cls._clear_object(item)

            value.clear()


class Vault:
    @staticmethod
    def create(
        path: str | Path,
        master_password: str,
    ) -> VaultSession:
        _validate_new_master_password(master_password)

        store = SQLiteVaultStore(path)

        if store.path.exists():
            raise VaultExistsError("vault file already exists")

        parameters = DEFAULT_KDF_PARAMETERS
        salt = create_salt()

        key = derive_key(
            master_password,
            salt,
            parameters,
        )

        nonce = create_nonce()
        document = _new_document()

        ciphertext = _encrypt_document(
            document,
            key,
            salt,
            parameters,
            nonce,
        )

        record = EncryptedVaultRecord(
            format_version=FORMAT_VERSION,
            kdf_algorithm=parameters.algorithm,
            kdf_memory_kib=parameters.memory_cost_kib,
            kdf_time_cost=parameters.time_cost,
            kdf_parallelism=parameters.parallelism,
            salt=salt,
            nonce=nonce,
            ciphertext=ciphertext,
        )

        try:
            store.create(record)

        except StorageError as exc:
            if store.path.exists():
                raise VaultExistsError(
                    "vault file already exists"
                ) from exc

            raise VaultStorageError(
                "vault database could not be created"
            ) from exc

        return VaultSession(
            store,
            key,
            record,
            document,
        )

    @staticmethod
    def open(
        path: str | Path,
        master_password: str,
    ) -> VaultSession:
        store = SQLiteVaultStore(path)

        try:
            record = store.read()

        except StorageReadError as exc:
            raise VaultFormatError(str(exc)) from exc

        parameters = _parameters_from_record(record)

        try:
            key = derive_key(
                master_password,
                record.salt,
                parameters,
            )

            aad = build_aad(
                record.format_version,
                parameters,
                record.salt,
            )

            plaintext = decrypt_payload(
                key,
                record.nonce,
                record.ciphertext,
                aad,
            )

        except (InvalidTag, ValueError) as exc:
            raise VaultUnlockError(
                "password is incorrect or vault authentication failed"
            ) from exc

        try:
            document = json.loads(
                plaintext.decode("utf-8")
            )

        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise VaultFormatError(
                "vault payload is damaged"
            ) from exc

        _validate_document(document)

        return VaultSession(
            store,
            key,
            record,
            document,
        )