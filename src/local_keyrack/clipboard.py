"""clipboard management with automatic sensitive data clearing."""

from __future__ import annotations


class ClipboardManager:
    def __init__(
        self,
        root,
        timeout_ms: int = 15_000,
    ) -> None:
        if type(timeout_ms) is not int or timeout_ms <= 0:
            raise ValueError("invalid clipboard timeout")

        self._root = root
        self._timeout_ms = timeout_ms
        self._generation = 0
        self._last_value: str | None = None

    def copy(self, value: str) -> None:
        if not isinstance(value, str) or not value:
            raise ValueError("clipboard value cannot be empty")

        self._generation += 1
        generation = self._generation

        self._root.clipboard_clear()
        self._root.clipboard_append(value)
        self._root.update_idletasks()

        self._last_value = value

        self._root.after(
            self._timeout_ms,
            lambda: self._clear_if_unchanged(
                value,
                generation,
            ),
        )

    def clear_pending_copy(self) -> None:
        if self._last_value is None:
            return

        self._clear_if_unchanged(
            self._last_value,
            self._generation,
        )

    def _clear_if_unchanged(
        self,
        expected_value: str,
        generation: int,
    ) -> None:
        if generation != self._generation:
            return

        if self._last_value != expected_value:
            return

        try:
            current_value = self._root.clipboard_get()
        except Exception:
            self._last_value = None
            return

        if current_value != expected_value:
            self._last_value = None
            return

        try:
            self._root.clipboard_clear()
            self._root.update_idletasks()
        except Exception:
            pass

        self._last_value = None