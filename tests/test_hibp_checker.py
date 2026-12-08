import hashlib
import urllib.error
from unittest.mock import patch

import pytest

from local_keyrack.hibp_checker import (
    HIBPError,
    HIBPNetworkError,
    HIBPResponseError,
    check_password_exposure,
)


class FakeResponse:
    def __init__(self, content, status=200):
        self.content = content
        self.status = status

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        if size >= 0:
            return self.content[:size]

        return self.content

    def getcode(self):
        return self.status


def make_response_for_password(password, count=42):
    complete_hash = hashlib.sha1(
        password.encode("utf-8"),
        usedforsecurity=False,
    ).hexdigest().upper()

    suffix = complete_hash[5:]

    return FakeResponse(
        f"{suffix}:{count}\r\n".encode("ascii")
    )


def test_known_password_is_found():
    password = "test-password"

    response = make_response_for_password(password, 42)

    with patch(
        "urllib.request.urlopen",
        return_value=response,
    ):
        result = check_password_exposure(password)

    assert result.found is True
    assert result.count == 42


def test_unknown_password_is_not_found():
    password = "unused-test-password"

    response = FakeResponse(
        (
            "00000000000000000000000000000000000:4\r\n"
        ).encode("ascii")
    )

    with patch(
        "urllib.request.urlopen",
        return_value=response,
    ):
        result = check_password_exposure(password)

    assert result.found is False
    assert result.count == 0


def test_zero_count_padding_is_ignored():
    password = "test-password-padding"

    complete_hash = hashlib.sha1(
        password.encode("utf-8"),
        usedforsecurity=False,
    ).hexdigest().upper()

    suffix = complete_hash[5:]

    response = FakeResponse(
        f"{suffix}:0\r\n".encode("ascii")
    )

    with patch(
        "urllib.request.urlopen",
        return_value=response,
    ):
        result = check_password_exposure(password)

    assert result.found is False
    assert result.count == 0


def test_only_five_hash_characters_are_sent():
    password = "private-test-password"

    complete_hash = hashlib.sha1(
        password.encode("utf-8"),
        usedforsecurity=False,
    ).hexdigest().upper()

    response = make_response_for_password(password)

    def fake_urlopen(request, timeout):
        assert request.full_url.endswith(
            complete_hash[:5]
        )

        assert complete_hash not in request.full_url
        assert password not in request.full_url

        assert request.get_header("Add-padding") == "true"
        assert request.get_header("User-agent") == "LOCAL-KEYRACK/0.1.0"

        assert timeout == 15

        return response

    with patch(
        "urllib.request.urlopen",
        side_effect=fake_urlopen,
    ):
        result = check_password_exposure(password)

    assert result.found is True


def test_empty_password_is_rejected_without_network_access():
    with patch(
        "urllib.request.urlopen"
    ) as mocked_request:
        with pytest.raises(ValueError):
            check_password_exposure("")

    mocked_request.assert_not_called()


def test_invalid_response_is_rejected():
    response = FakeResponse(
        b"INVALID_RESPONSE\r\n"
    )

    with patch(
        "urllib.request.urlopen",
        return_value=response,
    ):
        with pytest.raises(HIBPResponseError):
            check_password_exposure("test-password")


def test_network_failure_is_reported():
    with patch(
        "urllib.request.urlopen",
        side_effect=urllib.error.URLError("offline"),
    ):
        with pytest.raises(HIBPNetworkError):
            check_password_exposure("test-password")


def test_unexpected_status_is_rejected():
    response = FakeResponse(
        b"",
        status=500,
    )

    with patch(
        "urllib.request.urlopen",
        return_value=response,
    ):
        with pytest.raises(HIBPResponseError):
            check_password_exposure("test-password")


def test_negative_occurrence_count_is_rejected():
    password = "negative-count-test"

    complete_hash = hashlib.sha1(
        password.encode("utf-8"),
        usedforsecurity=False,
    ).hexdigest().upper()

    response = FakeResponse(
        f"{complete_hash[5:]}:-1\r\n".encode("ascii")
    )

    with patch(
        "urllib.request.urlopen",
        return_value=response,
    ):
        with pytest.raises(HIBPResponseError):
            check_password_exposure(password)


def test_invalid_timeout_is_rejected():
    with pytest.raises(ValueError):
        check_password_exposure(
            "test-password",
            timeout=0,
        )


def test_non_ascii_response_is_rejected():
    response = FakeResponse(b"\xff\xfe")

    with patch(
        "urllib.request.urlopen",
        return_value=response,
    ):
        with pytest.raises(HIBPResponseError):
            check_password_exposure("test-password")