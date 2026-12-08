from cryptography.exceptions import InvalidTag
import pytest

from local_keyrack.crypto import (
    DEFAULT_KDF_PARAMETERS,
    build_aad,
    create_nonce,
    create_salt,
    decrypt_payload,
    derive_key,
    encrypt_payload,
)


def test_argon2id_returns_a_32_byte_key():
    key = derive_key(
        "a sufficiently long master password",
        create_salt(),
    )
    assert len(key) == 32


def test_same_password_and_salt_produce_same_key():
    salt = create_salt()

    first = derive_key(
        "a sufficiently long master password",
        salt,
    )

    second = derive_key(
        "a sufficiently long master password",
        salt,
    )

    assert first == second


def test_different_salts_produce_different_keys():
    first = derive_key(
        "a sufficiently long master password",
        create_salt(),
    )

    second = derive_key(
        "a sufficiently long master password",
        create_salt(),
    )

    assert first != second


def test_aes_gcm_round_trip():
    salt = create_salt()
    key = derive_key(
        "a sufficiently long master password",
        salt,
    )
    nonce = create_nonce()
    aad = build_aad(
        1,
        DEFAULT_KDF_PARAMETERS,
        salt,
    )

    plaintext = b"vault payload"

    ciphertext = encrypt_payload(
        key,
        nonce,
        plaintext,
        aad,
    )

    assert decrypt_payload(
        key,
        nonce,
        ciphertext,
        aad,
    ) == plaintext


def test_ciphertext_tampering_is_rejected():
    salt = create_salt()
    key = derive_key(
        "a sufficiently long master password",
        salt,
    )
    nonce = create_nonce()
    aad = build_aad(
        1,
        DEFAULT_KDF_PARAMETERS,
        salt,
    )

    ciphertext = bytearray(
        encrypt_payload(
            key,
            nonce,
            b"secret",
            aad,
        )
    )

    ciphertext[0] ^= 1

    with pytest.raises(InvalidTag):
        decrypt_payload(
            key,
            nonce,
            bytes(ciphertext),
            aad,
        )


def test_aad_tampering_is_rejected():
    salt = create_salt()

    key = derive_key(
        "a sufficiently long master password",
        salt,
    )

    nonce = create_nonce()

    aad = build_aad(
        1,
        DEFAULT_KDF_PARAMETERS,
        salt,
    )

    changed_aad = build_aad(
        1,
        DEFAULT_KDF_PARAMETERS,
        create_salt(),
    )

    ciphertext = encrypt_payload(
        key,
        nonce,
        b"secret",
        aad,
    )

    with pytest.raises(InvalidTag):
        decrypt_payload(
            key,
            nonce,
            ciphertext,
            changed_aad,
        )


def test_nonce_generator_returns_fresh_values():
    assert create_nonce() != create_nonce()