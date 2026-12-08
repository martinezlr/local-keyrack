# Contributing to LOCAL KEYRACK

Thank you for your interest in contributing.

LOCAL KEYRACK is an open-source project focused on local credential storage and applied cryptography.

## Requirements

- Python 3.14.
- Git.
- Windows 11 64-bit for the currently tested environment.

## Development setup

Create a virtual environment:

    py -3.14 -m venv .venv

Install dependencies:

    .\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt

Install LOCAL KEYRACK:

    .\.venv\Scripts\python.exe -m pip install --no-deps -e .

## Before submitting changes

Run:

    .\.venv\Scripts\python.exe -m compileall -q .\src\local_keyrack

    .\.venv\Scripts\python.exe -m pytest -q

    .\.venv\Scripts\python.exe -m pip check

## Guidelines

- Preserve the existing module structure.
- Add automated tests for behavioral changes.
- Never implement custom cryptographic algorithms.
- Use established security libraries.
- Do not introduce telemetry or automatic network requests.
- Never include real credentials in tests.
- Document changes to the storage format.
- Check dependency licenses before adding packages.
- Preserve third-party license notices.
- Never expose sensitive data in logs or errors.

## Cryptographic changes

Changes involving encryption, key derivation, nonces, associated data or password verification require dedicated tests.

Security-sensitive changes must document their assumptions and failure behavior.

## Pull requests

Include:

- Description of the problem.
- Proposed solution.
- Tests added or updated.
- Security implications.
- Compatibility or migration considerations.

---

# Contribuir a LOCAL KEYRACK

Gracias por tu interés en colaborar.

LOCAL KEYRACK es un proyecto de código abierto centrado en el almacenamiento local de credenciales y la aplicación de criptografía.

## Requisitos

- Python 3.14.
- Git.
- Windows 11 de 64 bits para el entorno actualmente probado.

## Preparación

Crear entorno virtual e instalar las dependencias siguiendo las instrucciones del README.

## Antes de enviar cambios

Ejecutar la compilación, las pruebas automatizadas y la comprobación de dependencias.

## Normas

- Mantener la estructura modular.
- Añadir pruebas para los cambios funcionales.
- No implementar algoritmos criptográficos propios.
- Utilizar bibliotecas de seguridad contrastadas.
- No incorporar telemetría ni conexiones automáticas.
- No incluir credenciales reales en las pruebas.
- Documentar cambios del formato de almacenamiento.
- Revisar las licencias de nuevas dependencias.
- Conservar los avisos de terceros.
- No incluir información sensible en errores o registros.

## Cambios criptográficos

Cualquier modificación de cifrado, derivación de claves, nonces o datos autenticados debe incluir pruebas específicas.

## Solicitudes de cambios

Describe el problema, la solución, las pruebas, las implicaciones de seguridad y los posibles cambios de compatibilidad.

Project owner and maintainer: @martinezlr