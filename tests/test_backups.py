import sqlite3

import pytest

from local_keyrack import Vault
from local_keyrack.backups import (
    BackupValidationError,
    create_backup,
    restore_backup,
    verify_backup,
)

MASTER_PASSWORD = "test master password for backups 2026"
WRONG_PASSWORD = "different master password 2026"


def create_test_vault(path):
    session = Vault.create(path, MASTER_PASSWORD)

    session.add_entry(
        {
            "service": "BACKUP_SERVICE_SENTINEL",
            "username": "backup@example.test",
            "password": "BACKUP_PASSWORD_SENTINEL",
            "url": "https://example.test",
            "notes": "BACKUP_NOTES_SENTINEL",
            "category": "testing",
        }
    )

    session.close()


def test_create_backup(tmp_path):
    vault_path = tmp_path / "vault.lpv"
    backup_path = tmp_path / "vault.lpvbackup"

    create_test_vault(vault_path)

    result = create_backup(
        vault_path,
        backup_path,
    )

    assert result == backup_path
    assert backup_path.is_file()


def test_backup_contains_no_plaintext_credentials(tmp_path):
    vault_path = tmp_path / "vault.lpv"
    backup_path = tmp_path / "vault.lpvbackup"

    create_test_vault(vault_path)
    create_backup(vault_path, backup_path)

    contents = backup_path.read_bytes()

    markers = [
        b"BACKUP_SERVICE_SENTINEL",
        b"backup@example.test",
        b"BACKUP_PASSWORD_SENTINEL",
        b"https://example.test",
        b"BACKUP_NOTES_SENTINEL",
    ]

    assert all(marker not in contents for marker in markers)


def test_verify_backup_with_correct_password(tmp_path):
    vault_path = tmp_path / "vault.lpv"
    backup_path = tmp_path / "vault.lpvbackup"

    create_test_vault(vault_path)
    create_backup(vault_path, backup_path)

    assert verify_backup(
        backup_path,
        MASTER_PASSWORD,
    ) is True


def test_wrong_password_is_rejected(tmp_path):
    vault_path = tmp_path / "vault.lpv"
    backup_path = tmp_path / "vault.lpvbackup"

    create_test_vault(vault_path)
    create_backup(vault_path, backup_path)

    with pytest.raises(BackupValidationError):
        verify_backup(
            backup_path,
            WRONG_PASSWORD,
        )


def test_restore_backup_recovers_credentials(tmp_path):
    vault_path = tmp_path / "vault.lpv"
    backup_path = tmp_path / "vault.lpvbackup"
    restored_path = tmp_path / "restored.lpv"

    create_test_vault(vault_path)
    create_backup(vault_path, backup_path)

    session = Vault.open(vault_path, MASTER_PASSWORD)
    session.delete_entry(session.entries[0]["id"])
    session.close()

    restore_backup(
        backup_path,
        restored_path,
        MASTER_PASSWORD,
    )

    restored = Vault.open(
        restored_path,
        MASTER_PASSWORD,
    )

    entries = restored.entries

    assert len(entries) == 1
    assert entries[0]["service"] == "BACKUP_SERVICE_SENTINEL"
    assert entries[0]["password"] == "BACKUP_PASSWORD_SENTINEL"

    restored.close()

    original = Vault.open(vault_path, MASTER_PASSWORD)
    assert original.entries == []
    original.close()


def test_damaged_backup_is_rejected(tmp_path):
    backup_path = tmp_path / "damaged.lpvbackup"
    backup_path.write_bytes(b"damaged database")

    with pytest.raises(BackupValidationError):
        verify_backup(
            backup_path,
            MASTER_PASSWORD,
        )


def test_existing_backup_is_not_overwritten(tmp_path):
    vault_path = tmp_path / "vault.lpv"
    backup_path = tmp_path / "vault.lpvbackup"

    create_test_vault(vault_path)
    backup_path.write_bytes(b"existing backup")

    with pytest.raises(BackupValidationError):
        create_backup(vault_path, backup_path)

    assert backup_path.read_bytes() == b"existing backup"


def test_invalid_backup_extension_is_rejected(tmp_path):
    vault_path = tmp_path / "vault.lpv"
    backup_path = tmp_path / "backup.txt"

    create_test_vault(vault_path)

    with pytest.raises(BackupValidationError):
        create_backup(vault_path, backup_path)


def test_wrong_password_does_not_create_restored_vault(tmp_path):
    vault_path = tmp_path / "vault.lpv"
    backup_path = tmp_path / "vault.lpvbackup"
    restored_path = tmp_path / "restored.lpv"

    create_test_vault(vault_path)
    create_backup(vault_path, backup_path)

    original_contents = vault_path.read_bytes()

    with pytest.raises(BackupValidationError):
        restore_backup(
            backup_path,
            restored_path,
            WRONG_PASSWORD,
        )

    assert not restored_path.exists()
    assert vault_path.read_bytes() == original_contents


def test_backup_is_a_valid_sqlite_database(tmp_path):
    vault_path = tmp_path / "vault.lpv"
    backup_path = tmp_path / "vault.lpvbackup"

    create_test_vault(vault_path)
    create_backup(vault_path, backup_path)

    with sqlite3.connect(str(backup_path)) as connection:
        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

    assert integrity == "ok"


def test_restore_does_not_overwrite_existing_destination(tmp_path):
    vault_path = tmp_path / "vault.lpv"
    backup_path = tmp_path / "vault.lpvbackup"
    destination = tmp_path / "existing.lpv"

    create_test_vault(vault_path)
    create_backup(vault_path, backup_path)

    destination.write_bytes(b"preserve existing file")

    with pytest.raises(BackupValidationError):
        restore_backup(
            backup_path,
            destination,
            MASTER_PASSWORD,
        )

    assert destination.read_bytes() == b"preserve existing file"


def test_restore_rejects_same_backup_and_destination_path(tmp_path):
    vault_path = tmp_path / "vault.lpv"
    backup_path = tmp_path / "vault.lpvbackup"

    create_test_vault(vault_path)
    create_backup(vault_path, backup_path)

    with pytest.raises(BackupValidationError):
        restore_backup(
            backup_path,
            backup_path,
            MASTER_PASSWORD,
        )