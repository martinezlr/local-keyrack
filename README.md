# LOCAL KEYRACK

**Local encrypted desktop password manager**

A free and open-source desktop application for storing and managing passwords locally.

Gestor de contraseñas de escritorio, gratuito, de código abierto y completamente local.

---

# English

## Overview

LOCAL KEYRACK is a desktop password manager developed with Python.

It stores credentials locally using authenticated encryption. It does not require user accounts, cloud synchronization or subscriptions.

## Features

- Local password vault creation and unlocking.
- Argon2id password-based key derivation.
- AES-256-GCM authenticated encryption.
- SQLite local storage.
- Credential creation, editing, deletion and search.
- Cryptographically secure password generator.
- Automatic clipboard clearing after 15 seconds.
- Automatic inactivity locking after five minutes.
- Encrypted backup creation, verification and restoration.
- Master password changes.
- Optional Have I Been Pwned integration.
- Spanish and English interface.
- Automated test suite.
- GitHub Actions continuous integration.

## Technology

| Component | Technology |
|---|---|
| Language | Python 3.14 |
| Interface | CustomTkinter |
| Storage | SQLite |
| Key derivation | Argon2id |
| Encryption | AES-256-GCM |
| Password generation | Python secrets |
| Breach checking | Have I Been Pwned |
| Testing | pytest |
| CI | GitHub Actions |

## Cryptographic design

### Master password

The master password is never stored in the database or transmitted to a server.

It is used locally to derive a 256-bit encryption key using Argon2id.

Current default parameters:

- Memory: 19,456 KiB.
- Iterations: 2.
- Parallelism: 1.
- Salt: 16 random bytes.
- Derived key: 32 bytes.

### Vault encryption

The vault payload uses AES-256-GCM.

- Key size: 256 bits.
- Nonce size: 96 bits.
- Authentication tag: 128 bits.
- Authenticated associated data binds ciphertext to vault metadata.

A new randomly generated nonce is used for each encryption operation.

### Local storage

SQLite acts as a local storage container, not as an entirely encrypted database.

Sensitive vault contents are encrypted before storage.

Structural metadata, including format version, KDF parameters, salt and nonce, remains readable.

### Backups

Backups contain the encrypted vault database.

They use the same master password as the original vault.

Changing the master password does not update existing backups. Older backups continue to require the previous password.

## Have I Been Pwned

The optional Pwned Passwords auditor uses the k-anonymity range protocol.

1. SHA-1 is calculated locally.
2. Only the first five hexadecimal characters are transmitted.
3. Returned suffixes are compared locally.
4. The complete password and hash are never sent by the application.

SHA-1 is exclusively used for this compatibility protocol, never for vault encryption.

Checks require explicit user action.

K-anonymity reduces information disclosure but does not guarantee complete anonymity.

## Privacy

LOCAL KEYRACK does not include:

- User accounts.
- Cloud synchronization.
- Analytics.
- Advertising.
- Telemetry.
- Automatic breach checks.
- Remote credential storage.

## Requirements

- Windows 11 64-bit.
- Python 3.14.
- Internet access only for the optional breach auditor.

## Installation

Clone the repository:

    git clone https://github.com/martinezlr/local-keyrack.git
    cd local-keyrack

Create a virtual environment:

    py -3.14 -m venv .venv

Install dependencies:

    .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

Install LOCAL KEYRACK:

    .\.venv\Scripts\python.exe -m pip install --no-deps -e .

Run:

    .\.venv\Scripts\python.exe -m local_keyrack

## Tests

Check syntax:

    .\.venv\Scripts\python.exe -m compileall -q .\src\local_keyrack

Run automated tests:

    .\.venv\Scripts\python.exe -m pytest -q

Check dependencies:

    .\.venv\Scripts\python.exe -m pip check

## Security limitations

LOCAL KEYRACK has not undergone an independent professional security audit.

It cannot protect against malware, keyloggers, a compromised operating system or an attacker accessing an unlocked session.

Python does not guarantee complete zeroization of sensitive objects in memory.

Windows clipboard history and synchronization are outside application control.

There is no master password recovery mechanism.

Losing the master password means losing access to the vault unless a usable backup and its corresponding password are available.

Do not rely on this release for critical credentials before independent security review.

See [THREAT_MODEL.md](THREAT_MODEL.md) and [SECURITY.md](SECURITY.md).

## License

LOCAL KEYRACK is distributed under the MIT License.

See [LICENSE](LICENSE) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Maintainer

Project owner and maintainer: **@martinezlr**

---

# Español

## Descripción

LOCAL KEYRACK es un gestor de contraseñas de escritorio desarrollado en Python.

Almacena credenciales localmente utilizando cifrado autenticado. No necesita cuentas de usuario, sincronización en la nube ni suscripciones.

## Funcionalidades

- Creación y desbloqueo de bóvedas locales.
- Derivación de claves mediante Argon2id.
- Cifrado autenticado AES-256-GCM.
- Almacenamiento local mediante SQLite.
- Creación, edición, eliminación y búsqueda de credenciales.
- Generador criptográficamente seguro de contraseñas.
- Borrado automático del portapapeles después de 15 segundos.
- Bloqueo automático tras cinco minutos de inactividad.
- Creación, verificación y restauración de copias cifradas.
- Cambio de contraseña maestra.
- Integración opcional con Have I Been Pwned.
- Interfaz en español e inglés.
- Pruebas automatizadas.
- Integración continua mediante GitHub Actions.

## Tecnologías

| Componente | Tecnología |
|---|---|
| Lenguaje | Python 3.14 |
| Interfaz | CustomTkinter |
| Almacenamiento | SQLite |
| Derivación de claves | Argon2id |
| Cifrado | AES-256-GCM |
| Generador | Python secrets |
| Auditor de filtraciones | Have I Been Pwned |
| Pruebas | pytest |
| CI | GitHub Actions |

## Diseño criptográfico

### Contraseña maestra

La contraseña maestra nunca se almacena en la base de datos ni se transmite a un servidor.

Se utiliza localmente para derivar una clave de cifrado de 256 bits mediante Argon2id.

Parámetros predeterminados:

- Memoria: 19.456 KiB.
- Iteraciones: 2.
- Paralelismo: 1.
- Salt: 16 bytes aleatorios.
- Clave derivada: 32 bytes.

### Cifrado de la bóveda

El contenido utiliza AES-256-GCM.

- Clave: 256 bits.
- Nonce: 96 bits.
- Etiqueta de autenticación: 128 bits.
- Datos autenticados asociados vinculados a los metadatos de la bóveda.

Se genera un nonce aleatorio nuevo en cada operación de cifrado.

### Almacenamiento local

SQLite actúa como contenedor local, no como una base de datos completamente cifrada.

El contenido sensible se cifra antes de guardarse.

Los metadatos estructurales, incluidos la versión del formato, los parámetros KDF, el salt y el nonce, permanecen legibles.

### Copias de seguridad

Las copias contienen la base de datos cifrada.

Utilizan la misma contraseña maestra que la bóveda original.

Cambiar la contraseña maestra no modifica las copias anteriores. Las copias antiguas siguen necesitando la contraseña anterior.

## Have I Been Pwned

El auditor opcional utiliza el protocolo k-anonymity de Pwned Passwords.

1. SHA-1 se calcula localmente.
2. Solo se envían los cinco primeros caracteres hexadecimales.
3. Los sufijos recibidos se comparan localmente.
4. La contraseña y el hash completo nunca se envían desde la aplicación.

SHA-1 se utiliza exclusivamente para este protocolo, nunca para cifrar la bóveda.

Las comprobaciones requieren una acción expresa del usuario.

K-anonymity reduce la información compartida, pero no garantiza anonimato absoluto.

## Privacidad

LOCAL KEYRACK no incorpora:

- Cuentas de usuario.
- Sincronización en la nube.
- Analítica.
- Publicidad.
- Telemetría.
- Comprobaciones automáticas.
- Almacenamiento remoto de credenciales.

## Requisitos

- Windows 11 de 64 bits.
- Python 3.14.
- Conexión a Internet únicamente para el auditor opcional.

## Instalación

Clonar el repositorio:

    git clone https://github.com/martinezlr/local-keyrack.git
    cd local-keyrack

Crear entorno virtual:

    py -3.14 -m venv .venv

Instalar dependencias:

    .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

Instalar LOCAL KEYRACK:

    .\.venv\Scripts\python.exe -m pip install --no-deps -e .

Iniciar:

    .\.venv\Scripts\python.exe -m local_keyrack

## Pruebas

Comprobar sintaxis:

    .\.venv\Scripts\python.exe -m compileall -q .\src\local_keyrack

Ejecutar pruebas:

    .\.venv\Scripts\python.exe -m pytest -q

Comprobar dependencias:

    .\.venv\Scripts\python.exe -m pip check

## Limitaciones de seguridad

LOCAL KEYRACK no ha sido sometido a una auditoría profesional independiente.

No puede proteger frente a malware, keyloggers, un sistema operativo comprometido o un atacante con acceso a una sesión desbloqueada.

Python no garantiza la eliminación completa de objetos sensibles de memoria.

El historial y la sincronización del portapapeles de Windows quedan fuera del control de la aplicación.

No existe un mecanismo de recuperación de la contraseña maestra.

Olvidar la contraseña supone perder el acceso a la bóveda, salvo que exista una copia utilizable y se conozca la contraseña correspondiente.

No utilices esta versión para credenciales críticas hasta que haya recibido una revisión de seguridad independiente.

Consulta [THREAT_MODEL.md](THREAT_MODEL.md) y [SECURITY.md](SECURITY.md).

## Licencia

LOCAL KEYRACK se distribuye bajo la licencia MIT.

Consulta [LICENSE](LICENSE) y [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Mantenimiento

Propietario y mantenedor del proyecto: **@martinezlr**