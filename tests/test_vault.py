import sqlite3

import pytest

from local_keyrack import (
    Vault,
    VaultExistsError,
    VaultFormatError,
    VaultLockedError,
    VaultStorageError,
    VaultUnlockError,
    VaultValidationError,
)

from local_keyrack.storage import StorageWriteError

MASTER = "correct horse battery staple 2026"


def test_create_unlock_and_reopen_vault(tmp_path):
    path = tmp_path / "vault.lpv"

    session = Vault.create(path, MASTER)

    entry_id = session.add_entry(
        {
            "service": "Example Mail",
            "username": "alice@example.test",
            "password": "private-password-123",
            "url": "https://example.test",
            "notes": "private note marker",
            "category": "email",
            "tags": ["personal"],
        }
    )

    session.close()

    reopened = Vault.open(path, MASTER)
    entries = reopened.entries

    assert len(entries) == 1
    assert entries[0]["id"] == entry_id
    assert entries[0]["password"] == "private-password-123"
    assert entries[0]["notes"] == "private note marker"

    reopened.close()


def test_wrong_master_password_is_rejected(tmp_path):
    path = tmp_path / "vault.lpv"

    session = Vault.create(path, MASTER)
    session.close()

    with pytest.raises(VaultUnlockError):
        Vault.open(
            path,
            "a different master password",
        )


def test_plaintext_is_not_present_in_sqlite_file(tmp_path):
    path = tmp_path / "vault.lpv"

    session = Vault.create(path, MASTER)

    session.add_entry(
        {
            "service": "PLAINTEXT_SERVICE_SENTINEL",
            "username": "PLAINTEXT_USER_SENTINEL",
            "password": "PLAINTEXT_PASSWORD_SENTINEL",
            "notes": "PLAINTEXT_NOTES_SENTINEL",
        }
    )

    session.close()

    contents = path.read_bytes()

    for marker in (
        b"PLAINTEXT_SERVICE_SENTINEL",
        b"PLAINTEXT_USER_SENTINEL",
        b"PLAINTEXT_PASSWORD_SENTINEL",
        b"PLAINTEXT_NOTES_SENTINEL",
    ):
        assert marker not in contents


def test_each_save_uses_a_new_nonce(tmp_path):
    path = tmp_path / "vault.lpv"

    session = Vault.create(path, MASTER)

    first_nonce = session._record.nonce

    session.add_entry(
        {
            "service": "One",
            "password": "password-one",
        }
    )

    second_nonce = session._record.nonce

    session.add_entry(
        {
            "service": "Two",
            "password": "password-two",
        }
    )

    third_nonce = session._record.nonce

    assert len(
        {first_nonce, second_nonce, third_nonce}
    ) == 3

    session.close()


def test_metadata_tampering_is_rejected(tmp_path):
    path = tmp_path / "vault.lpv"

    session = Vault.create(path, MASTER)
    session.close()

    with sqlite3.connect(path) as connection:
        connection.execute(
            """
            UPDATE vault_blob
            SET kdf_memory_kib = kdf_memory_kib + 1
            WHERE id = 1
            """
        )

    with pytest.raises(VaultUnlockError):
        Vault.open(path, MASTER)


def test_ciphertext_tampering_is_rejected(tmp_path):
    path = tmp_path / "vault.lpv"

    session = Vault.create(path, MASTER)
    session.close()

    with sqlite3.connect(path) as connection:
        row = connection.execute(
            "SELECT ciphertext FROM vault_blob WHERE id = 1"
        ).fetchone()

        ciphertext = bytearray(row[0])
        ciphertext[0] ^= 1

        connection.execute(
            """
            UPDATE vault_blob
            SET ciphertext = ?
            WHERE id = 1
            """,
            (bytes(ciphertext),),
        )

    with pytest.raises(VaultUnlockError):
        Vault.open(path, MASTER)


def test_lock_clears_session_and_rejects_access(tmp_path):
    path = tmp_path / "vault.lpv"

    session = Vault.create(path, MASTER)
    session.close()

    assert session.is_locked

    with pytest.raises(VaultLockedError):
        _ = session.entries


def test_change_master_password_reencrypts_vault(tmp_path):
    path = tmp_path / "vault.lpv"

    session = Vault.create(path, MASTER)

    session.add_entry(
        {
            "service": "Example",
            "password": "stored-secret",
        }
    )

    session.change_master_password(
        "new master password for vault"
    )

    session.close()

    with pytest.raises(VaultUnlockError):
        Vault.open(path, MASTER)

    reopened = Vault.open(
        path,
        "new master password for vault",
    )

    assert reopened.entries[0]["password"] == "stored-secret"

    reopened.close()


def test_existing_file_is_not_overwritten(tmp_path):
    path = tmp_path / "existing.lpv"
    path.write_bytes(b"keep this file")

    with pytest.raises(VaultExistsError):
        Vault.create(path, MASTER)

    assert path.read_bytes() == b"keep this file"


def test_master_password_minimum_length_is_enforced(tmp_path):
    with pytest.raises(VaultValidationError):
        Vault.create(
            tmp_path / "vault.lpv",
            "short",
        )


def test_damaged_database_is_reported(tmp_path):
    path = tmp_path / "damaged.lpv"
    path.write_bytes(b"not a sqlite database")

    with pytest.raises(VaultFormatError):
        Vault.open(path, MASTER)


def test_delete_entry_persists(tmp_path):
    path = tmp_path / "vault.lpv"

    session = Vault.create(path, MASTER)

    entry_id = session.add_entry(
        {
            "service": "Example",
            "password": "secret",
        }
    )

    session.delete_entry(entry_id)
    session.close()

    reopened = Vault.open(path, MASTER)

    assert reopened.entries == []

    reopened.close()


def test_open_missing_file_does_not_create_database(tmp_path):
    path = tmp_path / "missing.lpv"

    with pytest.raises(VaultFormatError):
        Vault.open(path, MASTER)

    assert not path.exists()


def test_failed_write_locks_session_and_preserves_database(
    tmp_path,
    monkeypatch,
):
    path = tmp_path / "vault.lpv"

    session = Vault.create(path, MASTER)

    def fail_write(_record):
        raise StorageWriteError("simulated disk failure")

    monkeypatch.setattr(
        session._store,
        "write",
        fail_write,
    )

    with pytest.raises(VaultStorageError):
        session.add_entry(
            {
                "service": "Example",
                "password": "not-saved",
            }
        )

    assert session.is_locked

    reopened = Vault.open(path, MASTER)

    assert reopened.entries == []

    reopened.close()


def test_new_vaults_use_different_salts(tmp_path):
    first = Vault.create(
        tmp_path / "first.lpv",
        MASTER,
    )

    second = Vault.create(
        tmp_path / "second.lpv",
        MASTER,
    )

    assert first._record.salt != second._record.salt

    first.close()
    second.close()


def test_nonce_tampering_is_rejected(tmp_path):
    path = tmp_path / "vault.lpv"

    session = Vault.create(path, MASTER)
    session.close()

    with sqlite3.connect(path) as connection:
        row = connection.execute(
            "SELECT nonce FROM vault_blob WHERE id = 1"
        ).fetchone()

        nonce = bytearray(row[0])
        nonce[0] ^= 1

        connection.execute(
            """
            UPDATE vault_blob
            SET nonce = ?
            WHERE id = 1
            """,
            (bytes(nonce),),
        )

    with pytest.raises(VaultUnlockError):
        Vault.open(path, MASTER)


def test_entry_update_persists(tmp_path):
    path = tmp_path / "vault.lpv"

    session = Vault.create(path, MASTER)

    entry_id = session.add_entry(
        {
            "service": "Example",
            "password": "old-secret",
        }
    )

    session.update_entry(
        entry_id,
        {
            "username": "user@example.test",
            "password": "new-secret",
        },
    )

    session.close()

    reopened = Vault.open(path, MASTER)
    entry = reopened.entries[0]

    assert entry["username"] == "user@example.test"
    assert entry["password"] == "new-secret"

    reopened.close()


def test_master_password_is_not_present_in_database(tmp_path):
    path = tmp_path / "vault.lpv"

    session = Vault.create(path, MASTER)
    session.close()

    assert MASTER.encode("utf-8") not in path.read_bytes()