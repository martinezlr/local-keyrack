"""Pwned Passwords interface for LOCAL KEYRACK."""

from __future__ import annotations

import queue
import threading
from tkinter import ttk

import customtkinter as ctk

from .backup_ui import BackupEnabledApp
from .hibp_checker import (
    HIBPCheckResult,
    HIBPError,
    HIBPNetworkError,
    check_password_exposure,
)

PANEL_BG = "#121B2B"
CARD_BG = "#182438"
BORDER = "#29374D"
ACCENT = "#3978D8"
ACCENT_HOVER = "#2862B8"
TEXT = "#F3F4F6"
MUTED = "#9CA3AF"


class HIBPEnabledApp(BackupEnabledApp):
    def __init__(self) -> None:
        self._hibp_results = queue.Queue()
        self._hibp_generation = 0
        self._hibp_request_running = False
        self._hibp_entry_map = {}

        super().__init__()

    def _render_dashboard(self) -> None:
        requested_view = self.current_view

        if requested_view not in (
            "credentials",
            "generator",
        ):
            self.current_view = "credentials"

        super()._render_dashboard()

        if self.session is None:
            return

        sidebar = self.winfo_children()[0]

        self.hibp_nav = ctk.CTkButton(
            sidebar,
            text=self.t("hibp"),
            anchor="w",
            height=42,
            fg_color=(
                CARD_BG
                if requested_view == "hibp"
                else "transparent"
            ),
            hover_color=CARD_BG,
            command=self._show_hibp_view,
        )

        self.hibp_nav.pack(
            fill="x",
            padx=12,
            pady=3,
        )

        self.current_view = requested_view

        if requested_view == "backups":
            self._show_backups_view()

        elif requested_view == "hibp":
            self._show_hibp_view()

    def _invalidate_hibp_request(self) -> None:
        self._hibp_generation += 1
        self._hibp_request_running = False

    def _set_hibp_navigation(self, active: bool) -> None:
        navigation = getattr(self, "hibp_nav", None)

        if navigation is None:
            return

        try:
            if navigation.winfo_exists():
                navigation.configure(
                    fg_color=CARD_BG if active else "transparent"
                )
        except Exception:
            pass

    def _show_credentials_view(self) -> None:
        self._invalidate_hibp_request()
        super()._show_credentials_view()
        self._set_hibp_navigation(False)

    def _show_generator_view(self) -> None:
        self._invalidate_hibp_request()
        super()._show_generator_view()
        self._set_hibp_navigation(False)

    def _show_backups_view(self) -> None:
        self._invalidate_hibp_request()
        super()._show_backups_view()
        self._set_hibp_navigation(False)

    def _show_hibp_view(self) -> None:
        if self.session is None or self.workspace is None:
            return

        self.current_view = "hibp"

        self.credentials_nav.configure(
            fg_color="transparent"
        )
        self.generator_nav.configure(
            fg_color="transparent"
        )
        self.backups_nav.configure(
            fg_color="transparent"
        )
        self.hibp_nav.configure(
            fg_color=CARD_BG
        )

        self._clear_workspace()

        self.workspace.grid_columnconfigure(0, weight=1)
        self.workspace.grid_rowconfigure(2, weight=1)

        header = ctk.CTkFrame(
            self.workspace,
            fg_color="transparent",
        )
        header.grid(
            row=0,
            column=0,
            sticky="ew",
            pady=(0, 5),
        )

        ctk.CTkLabel(
            header,
            text=self.t("hibp"),
            font=ctk.CTkFont(
                size=25,
                weight="bold",
            ),
            text_color=TEXT,
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text=self.t("hibp_subtitle"),
            font=ctk.CTkFont(size=13),
            text_color=MUTED,
        ).pack(
            anchor="w",
            pady=(5, 0),
        )

        self.status_label = ctk.CTkLabel(
            self.workspace,
            text="",
            text_color="#9FC5A8",
            font=ctk.CTkFont(size=11),
            anchor="e",
        )
        self.status_label.grid(
            row=1,
            column=0,
            sticky="ew",
            pady=(0, 5),
        )

        container = ctk.CTkFrame(
            self.workspace,
            fg_color=PANEL_BG,
            corner_radius=14,
            border_width=1,
            border_color=BORDER,
        )
        container.grid(
            row=2,
            column=0,
            sticky="nsew",
        )

        content = ctk.CTkFrame(
            container,
            fg_color="transparent",
        )
        content.pack(
            fill="both",
            expand=True,
            padx=28,
            pady=25,
        )

        ctk.CTkLabel(
            content,
            text="Have I Been Pwned · Pwned Passwords",
            font=ctk.CTkFont(
                size=16,
                weight="bold",
            ),
            text_color=TEXT,
        ).pack(anchor="w")

        ctk.CTkLabel(
            content,
            text=self.t("hibp_privacy"),
            font=ctk.CTkFont(size=12),
            text_color=MUTED,
            justify="left",
            anchor="w",
            wraplength=670,
        ).pack(
            fill="x",
            anchor="w",
            pady=(12, 9),
        )

        ctk.CTkLabel(
            content,
            text=self.t("hibp_manual_notice"),
            font=ctk.CTkFont(size=12),
            text_color="#D7B97A",
            justify="left",
            anchor="w",
            wraplength=670,
        ).pack(
            fill="x",
            anchor="w",
            pady=(0, 10),
        )

        ctk.CTkLabel(
            content,
            text=self.t("hibp_frequency_note"),
            font=ctk.CTkFont(size=11),
            text_color=MUTED,
            justify="left",
            anchor="w",
            wraplength=670,
        ).pack(
            fill="x",
            anchor="w",
            pady=(0, 25),
        )

        ctk.CTkLabel(
            content,
            text=self.t("hibp_select_credential"),
            font=ctk.CTkFont(
                size=13,
                weight="bold",
            ),
            text_color=TEXT,
        ).pack(
            anchor="w",
            pady=(0, 8),
        )

        self._hibp_entry_map = {}

        for index, entry in enumerate(self.entries, start=1):
            service = entry.get("service", "")
            username = entry.get("username", "")

            display = service

            if username:
                display = f"{service} — {username}"

            if display in self._hibp_entry_map:
                display = f"{display} ({index})"

            self._hibp_entry_map[display] = entry

        available_entries = list(self._hibp_entry_map)

        if available_entries:
            self.hibp_selected_entry = ctk.StringVar(
                value=available_entries[0]
            )

            self.hibp_entry_selector = ctk.CTkOptionMenu(
                content,
                values=available_entries,
                variable=self.hibp_selected_entry,
                width=420,
                height=42,
                dynamic_resizing=True,
            )

            self.hibp_entry_selector.pack(
                anchor="w",
                fill="x",
                pady=(0, 20),
            )

        else:
            ctk.CTkLabel(
                content,
                text=self.t("hibp_no_credentials"),
                font=ctk.CTkFont(size=13),
                text_color=MUTED,
            ).pack(
                anchor="w",
                pady=(5, 20),
            )

        self.hibp_check_button = ctk.CTkButton(
            content,
            text=self.t("hibp_check_now"),
            height=44,
            width=260,
            command=self._check_selected_password,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            state="normal" if available_entries else "disabled",
        )
        self.hibp_check_button.pack(
            anchor="w",
            pady=(0, 22),
        )

        self.hibp_result_card = ctk.CTkFrame(
            content,
            fg_color=CARD_BG,
            corner_radius=10,
            border_width=1,
            border_color=BORDER,
        )
        self.hibp_result_card.pack(
            fill="both",
            expand=True,
        )

        self.hibp_result_label = ctk.CTkLabel(
            self.hibp_result_card,
            text="",
            font=ctk.CTkFont(size=14),
            text_color=MUTED,
            wraplength=600,
            justify="left",
        )
        self.hibp_result_label.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=20,
        )

    def _check_selected_password(self) -> None:
        if self.session is None:
            return

        if self._hibp_request_running:
            return

        selected_display = self.hibp_selected_entry.get()
        entry = self._hibp_entry_map.get(selected_display)

        if entry is None:
            return

        password = entry.get("password", "")

        if not password:
            self.hibp_result_label.configure(
                text=self.t("password_required"),
                text_color="#E88787",
            )
            return

        self._hibp_generation += 1
        request_id = self._hibp_generation
        self._hibp_request_running = True

        self.hibp_check_button.configure(
            state="disabled",
        )

        self.hibp_result_label.configure(
            text=self.t("hibp_checking"),
            text_color=MUTED,
        )

        def perform_check() -> None:
            try:
                result = check_password_exposure(password)
                self._hibp_results.put(
                    (request_id, result, None)
                )

            except Exception as exc:
                self._hibp_results.put(
                    (request_id, None, exc)
                )

        worker = threading.Thread(
            target=perform_check,
            daemon=True,
            name="local-keyrack-hibp-check",
        )
        worker.start()

        self.after(
            100,
            lambda: self._poll_hibp_result(request_id),
        )

    def _poll_hibp_result(self, request_id: int) -> None:
        if request_id != self._hibp_generation:
            return

        try:
            if not self.winfo_exists():
                return
        except RuntimeError:
            return

        try:
            result_id, result, error = self._hibp_results.get_nowait()

        except queue.Empty:
            self.after(
                100,
                lambda: self._poll_hibp_result(request_id),
            )
            return

        if result_id != request_id:
            self.after(
                100,
                lambda: self._poll_hibp_result(request_id),
            )
            return

        self._hibp_request_running = False

        if self.current_view != "hibp" or self.session is None:
            return

        self.hibp_check_button.configure(
            state="normal",
        )

        if error is not None:
            if isinstance(error, HIBPNetworkError):
                message = self.t("hibp_network_error")
            else:
                message = self.t("hibp_response_error")

            self.hibp_result_label.configure(
                text=message,
                text_color="#E88787",
            )
            return

        if not isinstance(result, HIBPCheckResult):
            self.hibp_result_label.configure(
                text=self.t("hibp_response_error"),
                text_color="#E88787",
            )
            return

        if result.found:
            message = self.t("hibp_found").format(
                count=result.count
            )
            color = "#E8A16D"

        else:
            message = self.t("hibp_not_found")
            color = "#9FC5A8"

        self.hibp_result_label.configure(
            text=message,
            text_color=color,
        )

    def _lock_vault(self, idle: bool = False) -> None:
        self._invalidate_hibp_request()
        super()._lock_vault(idle=idle)

    def _on_close(self) -> None:
        self._invalidate_hibp_request()
        super()._on_close()


def main() -> None:
    app = HIBPEnabledApp()
    app.mainloop()


if __name__ == "__main__":
    main()