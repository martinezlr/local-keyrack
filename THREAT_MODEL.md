# LOCAL KEYRACK — Threat Model

## 1. Purpose

This document describes the security objectives, protected assets, relevant threats and limitations of LOCAL KEYRACK.

## 2. Protected assets

| Asset | Description |
|---|---|
| Master password | Secret used for key derivation |
| Derived key | AES-256 encryption key |
| Credentials | Usernames, passwords and services |
| Notes | Private credential information |
| Vault | Encrypted SQLite payload |
| Backups | Encrypted copies of the vault |
| Unlocked session | Sensitive data held in memory |

## 3. Security design

### Key derivation

Argon2id is used for password-based key derivation.

Current parameters:

- Memory: 19,456 KiB.
- Iterations: 2.
- Parallelism: 1.
- Salt: 16 random bytes.
- Output key: 32 bytes.

### Authenticated encryption

AES-256-GCM protects the serialized vault payload.

- Key: 256 bits.
- Nonce: 96 bits.
- Authentication tag: 128 bits.
- Associated data binds ciphertext to vault metadata.

### Local storage

SQLite acts as a local storage container.

Sensitive vault contents are encrypted before storage.

Structural metadata remains readable.

The entire SQLite database is not claimed to be encrypted.

### Backups

Backups preserve the encrypted vault database.

They require the same master password as the source vault.

Restoration uses a new destination file and verifies the backup before publication.

### Clipboard

Clipboard contents copied by LOCAL KEYRACK are scheduled for clearing after 15 seconds.

The application checks whether the clipboard still contains the copied value before clearing it.

Windows clipboard history and synchronization remain outside application control.

### Session locking

The default inactivity timeout is five minutes.

Keyboard and mouse-button activity resets the timeout.

Manual locking is also available.

## 4. Threats considered

| Threat | Mitigation |
|---|---|
| Theft of vault file | Authenticated encryption |
| Incorrect master password | Authentication failure |
| Ciphertext manipulation | AES-GCM authentication |
| Metadata manipulation | Authenticated associated data |
| Backup theft | Encrypted backup payload |
| Accidental restore overwrite | Destination protection |
| Clipboard exposure | Conditional timed clearing |
| Unauthorized automatic network checks | Manual-only HIBP checks |

## 5. Out-of-scope threats

LOCAL KEYRACK cannot guarantee protection against:

- Malware running as the same user.
- Keyloggers.
- Screen capture tools.
- A compromised operating system.
- Physical access to an unlocked device.
- Memory inspection or process injection.
- Screenshots or external recording.
- Windows clipboard history.
- Ransomware or denial of service.
- Weak master passwords.
- Compromised Python interpreters or dependencies.
- Offline password guessing after theft of a vault.

## 6. Memory limitations

Python does not guarantee complete zeroization of sensitive objects.

Immutable strings, temporary copies, allocator behavior, swap files and system memory management may retain sensitive information.

The application must not claim perfect memory erasure.

## 7. Storage limitations

SQLite structural metadata is not encrypted.

Filesystem metadata and file sizes are not concealed.

Existing backups retain their previous master password after a password change.

## 8. Security assumptions

The model assumes:

- A trusted operating system.
- A trusted Python interpreter.
- Unmodified cryptographic dependencies.
- A sufficiently strong master password.
- Correct local filesystem operation.
- No malicious modification of the application.

## 9. Security status

LOCAL KEYRACK is an educational and portfolio project.

It has not undergone an independent professional security audit.

It is not represented as a professionally audited password manager.

Independent security review is required before relying on it for critical credentials.

---

# Modelo de amenazas

Este documento describe los objetivos de seguridad, los activos protegidos, las amenazas contempladas y las limitaciones de LOCAL KEYRACK.

La aplicación protege el contenido sensible mediante Argon2id y AES-256-GCM.

SQLite es un contenedor local, no una base de datos completamente cifrada.

La aplicación no puede garantizar protección frente a malware, sistemas operativos comprometidos o accesos a sesiones desbloqueadas.

Python no garantiza la eliminación completa de objetos sensibles de memoria.

No existe un mecanismo de recuperación de la contraseña maestra.

LOCAL KEYRACK no ha recibido una auditoría profesional independiente.

Propietario y mantenedor: @martinezlr