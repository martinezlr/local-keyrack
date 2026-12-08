"""cryptographic primitives used by local password vault."""

from __future__ import annotations

import json
import secrets
from dataclasses import asdict, dataclass

from argon2.low_level import Type, hash_secret_raw
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KEY_SIZE_BYTES = 32
SALT_SIZE_BYTES = 16
NONCE_SIZE_BYTES = 12
TAG_SIZE_BYTES = 16
FORMAT_VERSION = 1

MIN_MEMORY_KIB = 19_456
MAX_MEMORY_KIB = 65_536
MIN_TIME_COST = 1
MAX_TIME_COST = 5


@dataclass(frozen=True)
class KDFParameters:
    algorithm: str = "argon2id"
    memory_cost_kib: int = 19_456
    time_cost: int = 2
    parallelism: int = 1

    def validate(self) -> None:
        if self.algorithm != "argon2id":
            raise ValueError("unsupported key derivation algorithm")

        if type(self.memory_cost_kib) is not int:
            raise ValueError("invalid Argon2id memory parameter")

        if not MIN_MEMORY_KIB <= self.memory_cost_kib <= MAX_MEMORY_KIB:
            raise ValueError("unsupported Argon2id memory parameter")

        if type(self.time_cost) is not int:
            raise ValueError("invalid Argon2id time parameter")

        if not MIN_TIME_COST <= self.time_cost <= MAX_TIME_COST:
            raise ValueError("unsupported Argon2id time parameter")

        if self.parallelism != 1:
            raise ValueError("unsupported Argon2id parallelism")


DEFAULT_KDF_PARAMETERS = KDFParameters()


def derive_key(
    master_password: str,
    salt: bytes,
    parameters: KDFParameters = DEFAULT_KDF_PARAMETERS,
) -> bytes:
    if not isinstance(master_password, str) or not master_password:
        raise ValueError("master password cannot be empty")

    if not isinstance(salt, bytes) or len(salt) != SALT_SIZE_BYTES:
        raise ValueError("invalid vault salt")

    if not isinstance(parameters, KDFParameters):
        raise TypeError("invalid key derivation parameters")

    parameters.validate()

    return hash_secret_raw(
        secret=master_password.encode("utf-8"),
        salt=salt,
        time_cost=parameters.time_cost,
        memory_cost=parameters.memory_cost_kib,
        parallelism=parameters.parallelism,
        hash_len=KEY_SIZE_BYTES,
        type=Type.ID,
        version=19,
    )


def create_salt() -> bytes:
    return secrets.token_bytes(SALT_SIZE_BYTES)


def create_nonce() -> bytes:
    return secrets.token_bytes(NONCE_SIZE_BYTES)


def build_aad(
    format_version: int,
    parameters: KDFParameters,
    salt: bytes,
) -> bytes:
    if not isinstance(parameters, KDFParameters):
        raise TypeError("invalid key derivation parameters")

    parameters.validate()

    if format_version != FORMAT_VERSION:
        raise ValueError("unsupported vault format version")

    if not isinstance(salt, bytes) or len(salt) != SALT_SIZE_BYTES:
        raise ValueError("invalid vault salt")

    metadata = {
        "cipher": "AES-256-GCM",
        "format_version": format_version,
        "key_size_bytes": KEY_SIZE_BYTES,
        "kdf": asdict(parameters),
        "nonce_size_bytes": NONCE_SIZE_BYTES,
        "salt_hex": salt.hex(),
        "tag_size_bytes": TAG_SIZE_BYTES,
    }

    return json.dumps(
        metadata,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("ascii")


def encrypt_payload(
    key: bytes,
    nonce: bytes,
    plaintext: bytes,
    associated_data: bytes,
) -> bytes:
    if not isinstance(key, bytes) or len(key) != KEY_SIZE_BYTES:
        raise ValueError("invalid encryption key")

    if not isinstance(nonce, bytes) or len(nonce) != NONCE_SIZE_BYTES:
        raise ValueError("invalid AES-GCM nonce")

    if not isinstance(plaintext, bytes):
        raise TypeError("plaintext must be bytes")

    if not isinstance(associated_data, bytes):
        raise TypeError("associated data must be bytes")

    return AESGCM(key).encrypt(
        nonce,
        plaintext,
        associated_data,
    )


def decrypt_payload(
    key: bytes,
    nonce: bytes,
    ciphertext: bytes,
    associated_data: bytes,
) -> bytes:
    if not isinstance(key, bytes) or len(key) != KEY_SIZE_BYTES:
        raise ValueError("invalid encryption key")

    if not isinstance(nonce, bytes) or len(nonce) != NONCE_SIZE_BYTES:
        raise ValueError("invalid AES-GCM nonce")

    if not isinstance(ciphertext, bytes) or len(ciphertext) < TAG_SIZE_BYTES:
        raise ValueError("invalid ciphertext")

    if not isinstance(associated_data, bytes):
        raise TypeError("associated data must be bytes")

    try:
        return AESGCM(key).decrypt(
            nonce,
            ciphertext,
            associated_data,
        )

    except InvalidTag as exc:
        raise InvalidTag("vault authentication failed") from exc