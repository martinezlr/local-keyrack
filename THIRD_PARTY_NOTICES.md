# Third-party notices

LOCAL KEYRACK uses the following open-source dependencies.

Versions correspond to the development environment used for version 0.1.0.

## Runtime dependencies

| Package | Version | License |
|---|---:|---|
| argon2-cffi | 25.1.0 | MIT |
| argon2-cffi-bindings | 26.2.0 | MIT |
| cffi | 2.1.1 | MIT-0 |
| cryptography | 51.0.1 | Apache-2.0 OR BSD-3-Clause |
| customtkinter | 6.0.0 | CC0-1.0, MIT classifier also published |
| darkdetect | 0.8.0 | BSD |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause |
| pycparser | 3.12 | BSD-3-Clause |

## Development dependencies

| Package | Version | License |
|---|---:|---|
| colorama | 0.4.6 | BSD |
| iniconfig | 2.3.1 | MIT |
| pluggy | 1.7.0 | MIT |
| Pygments | 2.21.0 | BSD-2-Clause |
| pytest | 9.2.0 | MIT |

## Build dependency

| Package | Version | License |
|---|---|---|
| setuptools | >=77 | MIT |

## Special notices

### Argon2

argon2-cffi-bindings includes vendored Argon2 implementation code.

The original Argon2 implementation and the included BLAKE2 code contain CC0 notices. The encoding routines also retain their original attribution.

Original project:
https://github.com/P-H-C/phc-winner-argon2/

### CustomTkinter

CustomTkinter 6.0.0 publishes both CC0-1.0 license metadata and an MIT license classifier.

The upstream distribution contains the original license information. Its original notices must be retained.

https://github.com/TomSchimansky/CustomTkinter

### Cryptography

https://github.com/pyca/cryptography

The project is distributed under Apache-2.0 OR BSD-3-Clause.

## Original license preservation

LOCAL KEYRACK does not claim ownership of third-party packages.

Their original license texts, copyright notices and attribution requirements must be preserved whenever their source code or binaries are redistributed.

Dependency licenses must be reviewed again before upgrading versions.

LOCAL KEYRACK does not intentionally vendor third-party source code.

Project owner and maintainer: @martinezlr