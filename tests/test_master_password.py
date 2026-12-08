import pytest

from local_keyrack import (
    Vault,
    VaultStorageError,
    VaultUnlockError,
    VaultValidationError,
)
from local_keyrack.storage import (
    SQLiteVaultStore,
    StorageError,
)

OLD_PASSWORD = "old master password for testing 2026"
NEW_PASSWORD = "new master password for testing 2026"
ANOTHER_PASSWORD = "another master password for testing"


def create_test_vault(path):
    session = Vault.create(path, OLD_PASSWORD)

    session.add_entry(
        {
            "service": "MASTER_PASSWORD_TEST",
            "username": "master@example.test",
            "password": "PRESERVED_TEST_PASSWORD",
            "url": "https://example.test",
            "notes": "master password change test",
            "category": "testing",
            "tags": ["test"],
        }
    )

    return session


def test_change_master_password_preserves_credentials(tmp_path):
    vault_path = tmp_path / "vault.lpv"

    session = create_test_vault(vault_path)

    session.change_master_password(NEW_PASSWORD)
    session.close()

    with pytest.raises(VaultUnlockError):
        Vault.open(vault_path, OLD_PASSWORD)

    reopened = Vault.open(vault_path, NEW_PASSWORD)

    entries = reopened.entries

    assert len(entries) == 1
    assert entries[0]["service"] == "MASTER_PASSWORD_TEST"
    assert entries[0]["username"] == "master@example.test"
    assert entries[0]["password"] == "PRESERVED_TEST_PASSWORD"
    assert entries[0]["tags"] == ["test"]

    reopened.close()


def test_password_change_generates_new_salt_and_nonce(tmp_path):
    vault_path = tmp_path / "vault.lpv"

    session = create_test_vault(vault_path)

    before = SQLiteVaultStore(vault_path).read()

    session.change_master_password(NEW_PASSWORD)

    after = SQLiteVaultStore(vault_path).read()

    assert before.salt != after.salt
    assert before.nonce != after.nonce
    assert before.ciphertext != after.ciphertext

    session.close()


def test_invalid_new_password_does_not_modify_vault(tmp_path):
    vault_path = tmp_path / "vault.lpv"

    session = create_test_vault(vault_path)
    original_record = SQLiteVaultStore(vault_path).read()

    with pytest.raises(VaultValidationError):
        session.change_master_password("short")

    current_record = SQLiteVaultStore(vault_path).read()

    assert current_record == original_record
    assert not session.is_locked

    session.close()


def test_empty_new_password_is_rejected(tmp_path):
    vault_path = tmp_path / "vault.lpv"

    session = create_test_vault(vault_path)

    with pytest.raises(VaultValidationError):
        session.change_master_password("")

    assert not session.is_locked

    session.close()


def test_failed_storage_write_preserves_old_password(tmp_path, monkeypatch):
    vault_path = tmp_path / "vault.lpv"

    session = create_test_vault(vault_path)

    def fail_write(_record):
        raise StorageError("simulated storage failure")

    monkeypatch.setattr(
        session._store,
        "write",
        fail_write,
    )

    with pytest.raises(VaultStorageError):
        session.change_master_password(NEW_PASSWORD)

    assert session.is_locked

    reopened = Vault.open(vault_path, OLD_PASSWORD)

    assert len(reopened.entries) == 1

    reopened.close()


def test_uncertain_write_outcome_uses_committed_password(
    tmp_path,
    monkeypatch,
):
    vault_path = tmp_path / "vault.lpv"

    session = create_test_vault(vault_path)
    original_write = session._store.write

    def write_then_raise(record):
        original_write(record)
        raise StorageError("simulated uncertain commit result")

    monkeypatch.setattr(
        session._store,
        "write",
        write_then_raise,
    )

    with pytest.raises(VaultStorageError):
        session.change_master_password(NEW_PASSWORD)

    assert session.is_locked

    with pytest.raises(VaultUnlockError):
        Vault.open(vault_path, OLD_PASSWORD)

    reopened = Vault.open(vault_path, NEW_PASSWORD)

    assert len(reopened.entries) == 1

    reopened.close()


def test_master_password_can_be_changed_twice(tmp_path):
    vault_path = tmp_path / "vault.lpv"

    session = create_test_vault(vault_path)

    session.change_master_password(NEW_PASSWORD)
    session.change_master_password(ANOTHER_PASSWORD)
    session.close()

    with pytest.raises(VaultUnlockError):
        Vault.open(vault_path, OLD_PASSWORD)

    with pytest.raises(VaultUnlockError):
        Vault.open(vault_path, NEW_PASSWORD)

    reopened = Vault.open(
        vault_path,
        ANOTHER_PASSWORD,
    )

    assert len(reopened.entries) == 1

    reopened.close()