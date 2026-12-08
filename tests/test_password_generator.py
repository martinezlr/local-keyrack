import string

import pytest

from local_keyrack.password_generator import (
    AMBIGUOUS_CHARACTERS,
    DEFAULT_LENGTH,
    MAX_LENGTH,
    MIN_LENGTH,
    generate_password,
)


def test_default_password_has_expected_length():
    password = generate_password()

    assert len(password) == DEFAULT_LENGTH


def test_password_respects_custom_length():
    password = generate_password(length=32)

    assert len(password) == 32


def test_all_selected_character_groups_are_present():
    password = generate_password(
        length=24,
        lowercase=True,
        uppercase=True,
        digits=True,
        symbols=True,
    )

    assert any(character in string.ascii_lowercase for character in password)
    assert any(character in string.ascii_uppercase for character in password)
    assert any(character in string.digits for character in password)
    assert any(character in string.punctuation for character in password)


def test_password_can_use_only_lowercase():
    password = generate_password(
        length=24,
        lowercase=True,
        uppercase=False,
        digits=False,
        symbols=False,
        exclude_ambiguous=False,
    )

    assert all(character in string.ascii_lowercase for character in password)


def test_password_can_use_only_digits():
    password = generate_password(
        length=24,
        lowercase=False,
        uppercase=False,
        digits=True,
        symbols=False,
        exclude_ambiguous=False,
    )

    assert all(character in string.digits for character in password)


def test_ambiguous_characters_are_excluded():
    password = generate_password(
        length=128,
        exclude_ambiguous=True,
    )

    assert not any(
        character in AMBIGUOUS_CHARACTERS
        for character in password
    )


def test_password_length_boundaries():
    assert len(generate_password(length=MIN_LENGTH)) == MIN_LENGTH
    assert len(generate_password(length=MAX_LENGTH)) == MAX_LENGTH


@pytest.mark.parametrize(
    "length",
    [7, 129, 0, -1],
)
def test_invalid_length_is_rejected(length):
    with pytest.raises(ValueError):
        generate_password(length=length)


def test_boolean_length_is_rejected():
    with pytest.raises(ValueError):
        generate_password(length=True)


def test_empty_character_selection_is_rejected():
    with pytest.raises(ValueError):
        generate_password(
            lowercase=False,
            uppercase=False,
            digits=False,
            symbols=False,
        )