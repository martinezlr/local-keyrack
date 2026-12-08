"""optional Pwned Passwords range checker."""

from __future__ import annotations

import hashlib
import re
import urllib.error
import urllib.request
from dataclasses import dataclass

HIBP_RANGE_URL = "https://api.pwnedpasswords.com/range/"
HIBP_USER_AGENT = "LOCAL-KEYRACK/0.1.0"

REQUEST_TIMEOUT_SECONDS = 15
MAX_RESPONSE_BYTES = 2_000_000

HASH_PREFIX_LENGTH = 5
SHA1_SUFFIX_LENGTH = 35

HEX_PATTERN = re.compile(r"^[0-9A-F]{35}$")


class HIBPError(Exception):
    """base exception for Pwned Passwords checks."""


class HIBPNetworkError(HIBPError):
    """raised when the remote service cannot be reached."""


class HIBPResponseError(HIBPError):
    """raised when the remote response is invalid."""


@dataclass(frozen=True)
class HIBPCheckResult:
    found: bool
    count: int


def _calculate_sha1(password: str) -> str:
    return hashlib.sha1(
        password.encode("utf-8"),
        usedforsecurity=False,
    ).hexdigest().upper()


def _parse_response(
    response_text: str,
    expected_suffix: str,
) -> HIBPCheckResult:
    if not isinstance(response_text, str):
        raise HIBPResponseError(
            "invalid Pwned Passwords response"
        )

    found_count = 0

    for line in response_text.splitlines():
        if not line:
            continue

        try:
            suffix, raw_count = line.strip().upper().split(":", 1)
        except ValueError as exc:
            raise HIBPResponseError(
                "invalid Pwned Passwords response"
            ) from exc

        if not HEX_PATTERN.fullmatch(suffix):
            raise HIBPResponseError(
                "invalid hash suffix in response"
            )

        try:
            count = int(raw_count)
        except ValueError as exc:
            raise HIBPResponseError(
                "invalid prevalence count in response"
            ) from exc

        if count < 0:
            raise HIBPResponseError(
                "negative prevalence count in response"
            )

        if count == 0:
            continue

        if suffix == expected_suffix:
            found_count = count

    return HIBPCheckResult(
        found=found_count > 0,
        count=found_count,
    )


def check_password_exposure(
    password: str,
    timeout: int = REQUEST_TIMEOUT_SECONDS,
) -> HIBPCheckResult:
    if not isinstance(password, str) or password == "":
        raise ValueError("password cannot be empty")

    if type(timeout) is not int or timeout <= 0:
        raise ValueError("invalid request timeout")

    complete_hash = _calculate_sha1(password)

    prefix = complete_hash[:HASH_PREFIX_LENGTH]
    suffix = complete_hash[HASH_PREFIX_LENGTH:]

    request = urllib.request.Request(
        f"{HIBP_RANGE_URL}{prefix}",
        headers={
            "User-Agent": HIBP_USER_AGENT,
            "Add-Padding": "true",
        },
        method="GET",
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=timeout,
        ) as response:
            status = getattr(response, "status", None)

            if status is None:
                status = response.getcode()

            if status != 200:
                raise HIBPResponseError(
                    "unexpected Pwned Passwords status"
                )

            raw_response = response.read(
                MAX_RESPONSE_BYTES + 1
            )

    except HIBPError:
        raise

    except (
        urllib.error.URLError,
        TimeoutError,
        OSError,
    ) as exc:
        raise HIBPNetworkError(
            "Pwned Passwords service is unavailable"
        ) from exc

    if len(raw_response) > MAX_RESPONSE_BYTES:
        raise HIBPResponseError(
            "Pwned Passwords response is too large"
        )

    try:
        response_text = raw_response.decode("ascii")
    except UnicodeDecodeError as exc:
        raise HIBPResponseError(
            "Pwned Passwords response is not valid ASCII"
        ) from exc

    return _parse_response(
        response_text,
        suffix,
    )