"""settings interface for LOCAL KEYRACK."""

from __future__ import annotations

import customtkinter as ctk

from . import Vault, VaultError, VaultUnlockError
from .hibp_ui import HIBPEnabledApp

PANEL_BG = "#121B2B"
CARD_BG = "#182438"
BORDER = "#29374D"
ACCENT = "#3978D8"
ACCENT_HOVER = "#2862B8"
TEXT = "#F3F4F6"
MUTED = "#9CA3AF"


class SettingsEnabledApp(HIBPEnabledApp):
    def _render_dashboard(self) -> None:
        requested_view = self.current_view

        if requested_view not in (
            "credentials",
            "generator",
            "backups",
            "hibp",
            "settings",
        ):
            requested_view = "credentials"

        if requested_view == "settings":
            self.current_view = "credentials"

        super()._render_dashboard()

        if self.session is None:
            return

        sidebar = self.winfo_children()[0]

        self.settings_nav = ctk.CTkButton(
            sidebar,
            text=self.t("settings"),
            anchor="w",
            height=42,
            fg_color=(
                CARD_BG
                if requested_view == "settings"
                else "transparent"
            ),
            hover_color=CARD_BG,
            command=self._show_settings_view,
        )

        self.settings_nav.pack(
            fill="x",
            padx=12,
            pady=3,
        )

        self.current_view = requested_view

        if requested_view == "settings":
            self._show_settings_view()

    def _set_settings_navigation(self, active: bool) -> None:
        navigation = getattr(self, "settings_nav", None)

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
        super()._show_credentials_view()
        self._set_settings_navigation(False)

    def _show_generator_view(self) -> None:
        super()._show_generator_view()
        self._set_settings_navigation(False)

    def _show_backups_view(self) -> None:
        super()._show_backups_view()
        self._set_settings_navigation(False)

    def _show_hibp_view(self) -> None:
        super()._show_hibp_view()
        self._set_settings_navigation(False)

    def _show_settings_view(self) -> None:
        if self.session is None or self.workspace is None:
            return

        self.current_view = "settings"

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
            fg_color="transparent"
        )
        self.settings_nav.configure(
            fg_color=CARD_BG
        )

        self._invalidate_hibp_request()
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
            text=self.t("settings"),
            font=ctk.CTkFont(
                size=25,
                weight="bold",
            ),
            text_color=TEXT,
        ).pack(anchor="w")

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
            padx=30,
            pady=30,
        )

        ctk.CTkLabel(
            content,
            text=self.t("change_master_password"),
            font=ctk.CTkFont(
                size=16,
                weight="bold",
            ),
            text_color=TEXT,
        ).pack(anchor="w")

        ctk.CTkLabel(
            content,
            text=self.t("change_master_password_hint"),
            font=ctk.CTkFont(size=12),
            text_color=MUTED,
            justify="left",
            wraplength=620,
        ).pack(
            anchor="w",
            pady=(7, 24),
        )

        card = ctk.CTkFrame(
            content,
            fg_color=CARD_BG,
            corner_radius=10,
            border_width=1,
            border_color=BORDER,
        )
        card.pack(fill="x")

        ctk.CTkLabel(
            card,
            text=self.t("change_master_password"),
            text_color=TEXT,
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
        ).pack(
            anchor="w",
            padx=18,
            pady=(18, 8),
        )

        ctk.CTkLabel(
            card,
            text=self.t("change_master_password_hint"),
            text_color=MUTED,
            font=ctk.CTkFont(size=11),
        ).pack(
            anchor="w",
            padx=18,
            pady=(0, 14),
        )

        ctk.CTkButton(
            card,
            text=self.t("change_master_password"),
            height=42,
            width=250,
            command=self._open_password_change_dialog,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
        ).pack(
            anchor="w",
            padx=18,
            pady=(0, 18),
        )

        warning = ctk.CTkLabel(
            content,
            text=self.t("backup_password_warning"),
            text_color="#D7B97A",
            font=ctk.CTkFont(size=12),
            justify="left",
            anchor="w",
            wraplength=650,
        )
        warning.pack(
            fill="x",
            anchor="w",
            pady=(25, 0),
        )

    def _open_password_change_dialog(self) -> None:
        if self.session is None:
            return

        dialog = ctk.CTkToplevel(self)
        dialog.title(self.t("change_master_password"))
        dialog.geometry("490x460")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()

        frame = ctk.CTkFrame(
            dialog,
            fg_color="transparent",
        )
        frame.pack(
            fill="both",
            expand=True,
            padx=25,
            pady=22,
        )

        ctk.CTkLabel(
            frame,
            text=self.t("change_master_password"),
            font=ctk.CTkFont(
                size=20,
                weight="bold",
            ),
            text_color=TEXT,
        ).pack(
            anchor="w",
            pady=(0, 18),
        )

        fields = {}

        for key in (
            "current_password",
            "new_password",
            "confirm_new_password",
        ):
            ctk.CTkLabel(
                frame,
                text=self.t(key),
                text_color=TEXT,
                font=ctk.CTkFont(size=12),
            ).pack(
                anchor="w",
                pady=(7, 5),
            )

            widget = ctk.CTkEntry(
                frame,
                height=40,
                show="•",
                placeholder_text=self.t(key),
            )
            widget.pack(fill="x")

            fields[key] = widget

        error_label = ctk.CTkLabel(
            frame,
            text="",
            text_color="#E88787",
            font=ctk.CTkFont(size=11),
            wraplength=420,
        )
        error_label.pack(
            anchor="w",
            pady=(10, 0),
        )

        def clear_fields() -> None:
            for widget in fields.values():
                try:
                    widget.delete(0, "end")
                except Exception:
                    pass

        def submit() -> None:
            current_password = fields["current_password"].get()
            new_password = fields["new_password"].get()
            confirmation = fields["confirm_new_password"].get()

            if not current_password:
                error_label.configure(
                    text=self.t("missing_password")
                )
                return

            if not new_password or not confirmation:
                error_label.configure(
                    text=self.t("missing_password")
                )
                return

            if len(new_password) < 12:
                error_label.configure(
                    text=self.t("weak_password")
                )
                return

            if new_password != confirmation:
                error_label.configure(
                    text=self.t("passwords_differ")
                )
                return

            if current_password == new_password:
                error_label.configure(
                    text=self.t("operation_failed")
                )
                return

            verification_session = None

            try:
                verification_session = Vault.open(
                    self.session.path,
                    current_password,
                )

                verification_session.close()
                verification_session = None

                self.session.change_master_password(
                    new_password
                )

            except VaultUnlockError:
                clear_fields()
                error_label.configure(
                    text=self.t("current_password_incorrect")
                )
                fields["current_password"].focus_set()
                return

            except VaultError:
                clear_fields()

                if self.session is None or self.session.is_locked:
                    dialog.destroy()
                    self._lock_vault()
                    return

                error_label.configure(
                    text=self.t("operation_failed")
                )
                return

            except Exception:
                clear_fields()
                error_label.configure(
                    text=self.t("operation_failed")
                )
                return

            finally:
                if verification_session is not None:
                    verification_session.close()

            clear_fields()
            dialog.destroy()

            self._notify(
                self.t("master_password_changed")
            )

        buttons = ctk.CTkFrame(
            frame,
            fg_color="transparent",
        )
        buttons.pack(
            side="bottom",
            fill="x",
            pady=(18, 0),
        )

        ctk.CTkButton(
            buttons,
            text=self.t("cancel"),
            command=lambda: (
                clear_fields(),
                dialog.destroy(),
            ),
            width=120,
            fg_color=CARD_BG,
            hover_color=BORDER,
        ).pack(
            side="right",
            padx=(8, 0),
        )

        ctk.CTkButton(
            buttons,
            text=self.t("save"),
            command=submit,
            width=130,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
        ).pack(side="right")

        fields["current_password"].bind(
            "<Return>",
            lambda _event: submit(),
        )

        fields["current_password"].focus_set()


def main() -> None:
    app = SettingsEnabledApp()
    app.mainloop()


if __name__ == "__main__":
    main()