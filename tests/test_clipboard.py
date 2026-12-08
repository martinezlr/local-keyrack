import pytest

from local_keyrack.clipboard import ClipboardManager


class FakeClipboard:
    def __init__(self):
        self.value = ""
        self.callbacks = []

    def clipboard_clear(self):
        self.value = ""

    def clipboard_append(self, value):
        self.value = value

    def clipboard_get(self):
        if not self.value:
            raise RuntimeError("clipboard is empty")

        return self.value

    def update_idletasks(self):
        pass

    def after(self, delay, callback):
        self.callbacks.append(callback)

    def run_next_callback(self):
        callback = self.callbacks.pop(0)
        callback()


def test_clipboard_clears_after_timeout():
    root = FakeClipboard()
    manager = ClipboardManager(root)

    manager.copy("temporary-secret")

    assert root.value == "temporary-secret"

    root.run_next_callback()

    assert root.value == ""


def test_new_clipboard_content_is_not_removed():
    root = FakeClipboard()
    manager = ClipboardManager(root)

    manager.copy("application-secret")

    root.clipboard_clear()
    root.clipboard_append("user-copied-content")

    root.run_next_callback()

    assert root.value == "user-copied-content"


def test_old_timer_does_not_clear_newer_copy():
    root = FakeClipboard()
    manager = ClipboardManager(root)

    manager.copy("first-secret")
    manager.copy("second-secret")

    root.run_next_callback()

    assert root.value == "second-secret"

    root.run_next_callback()

    assert root.value == ""


def test_manual_clear_only_removes_unchanged_content():
    root = FakeClipboard()
    manager = ClipboardManager(root)

    manager.copy("temporary-secret")
    manager.clear_pending_copy()

    assert root.value == ""


def test_manual_clear_preserves_new_user_content():
    root = FakeClipboard()
    manager = ClipboardManager(root)

    manager.copy("application-secret")

    root.clipboard_clear()
    root.clipboard_append("new-user-content")

    manager.clear_pending_copy()

    assert root.value == "new-user-content"


def test_empty_values_are_rejected():
    root = FakeClipboard()
    manager = ClipboardManager(root)

    with pytest.raises(ValueError):
        manager.copy("")


def test_invalid_timeout_is_rejected():
    root = FakeClipboard()

    with pytest.raises(ValueError):
        ClipboardManager(root, timeout_ms=0)