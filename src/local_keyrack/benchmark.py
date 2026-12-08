"""measure Argon2id configurations on the current system."""

from __future__ import annotations

import statistics
import time

from .crypto import (
    DEFAULT_KDF_PARAMETERS,
    KDFParameters,
    create_salt,
    derive_key,
)

RUNS = 5

PROFILES = [
    (
        "OWASP minimum",
        DEFAULT_KDF_PARAMETERS,
    ),
    (
        "OWASP higher-memory alternative",
        KDFParameters(
            memory_cost_kib=47_104,
            time_cost=1,
            parallelism=1,
        ),
    ),
    (
        "64 MiB comparison",
        KDFParameters(
            memory_cost_kib=65_536,
            time_cost=2,
            parallelism=1,
        ),
    ),
]


def measure_profile(
    password: str,
    parameters: KDFParameters,
) -> list[float]:
    durations = []

    for _ in range(RUNS):
        salt = create_salt()

        started = time.perf_counter()

        derive_key(
            password,
            salt,
            parameters,
        )

        durations.append(
            time.perf_counter() - started
        )

    return durations


def main() -> None:
    password = "benchmark-only-password-not-used-for-a-vault"

    print("LOCAL PASSWORD VAULT")
    print("ARGON2ID BENCHMARK")
    print(f"runs per profile: {RUNS}")
    print()

    for name, parameters in PROFILES:
        durations = measure_profile(
            password,
            parameters,
        )

        memory_mib = parameters.memory_cost_kib / 1024

        print(name)
        print(f"memory: {memory_mib:.1f} MiB")
        print(f"iterations: {parameters.time_cost}")
        print(f"parallelism: {parameters.parallelism}")
        print(
            f"median: {statistics.median(durations):.3f} seconds"
        )
        print(
            f"minimum: {min(durations):.3f} seconds"
        )
        print(
            f"maximum: {max(durations):.3f} seconds"
        )
        print("-" * 40)

    print()
    print("benchmark completed")
    print("no vault files were created or modified")


if __name__ == "__main__":
    main()