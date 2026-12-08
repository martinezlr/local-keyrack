"""cryptographically secure password generator."""

from __future__ import annotations

import secrets
import string

MIN_LENGTH = 8
MAX_LENGTH = 128
DEFAULT_LENGTH = 24

AMBIGUOUS_CHARACTERS = set("Il1O0o|`'\"")

LOWERCASE = string.ascii_lowercase
UPPERCASE = string.ascii_uppercase
DIGITS = string.digits
SYMBOLS = string.punctuation


def generate_password(
    length: int = DEFAULT_LENGTH,
    lowercase: bool = True,
    uppercase: bool = True,
    digits: bool = True,
    symbols: bool = True,
    exclude_ambiguous: bool = True,
) -> str:
    if type(length) is not int:
        raise ValueError("password length must be an integer")

    if not MIN_LENGTH <= length <= MAX_LENGTH:
        raise ValueError("password length is outside supported limits")

    if not any((lowercase, uppercase, digits, symbols)):
        raise ValueError("at least one character group must be selected")

    groups = []

    if lowercase:
        groups.append(LOWERCASE)

    if uppercase:
        groups.append(UPPERCASE)

    if digits:
        groups.append(DIGITS)

    if symbols:
        groups.append(SYMBOLS)

    if exclude_ambiguous:
        groups = [
            "".join(
                character
                for character in group
                if character not in AMBIGUOUS_CHARACTERS
            )
            for group in groups
        ]

    if any(not group for group in groups):
        raise ValueError("a selected character group is empty")

    if length < len(groups):
        raise ValueError(
            "password length is too short for selected character groups"
        )

    alphabet = "".join(groups)

    password_characters = [
        secrets.choice(group)
        for group in groups
    ]

    remaining = length - len(password_characters)

    password_characters.extend(
        secrets.choice(alphabet)
        for _ in range(remaining)
    )

    for index in range(len(password_characters) - 1, 0, -1):
        swap_index = secrets.randbelow(index + 1)

        password_characters[index], password_characters[swap_index] = (
            password_characters[swap_index],
            password_characters[index],
        )

    return "".join(password_characters)