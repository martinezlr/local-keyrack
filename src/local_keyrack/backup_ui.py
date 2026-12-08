"""backup interface for LOCAL KEYRACK."""

from __future__ import annotations

from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from . import Vault, VaultError
from .app import VaultApp
from .backups import (
    BackupError,
    create_backup,
    restore_backup,
    verify_backup,
)

PANEL_BG = "#121B2B"
CARD_BG = "#182438"
BORDER = "#29374D"
ACCENT = "#3978D8"
ACCENT_HOVER = "#2862B8"
TEXT = "#F3F4F6"
MUTED = "#9CA3AF"


class BackupEnabledApp(VaultApp):
    def _render_dashboard(self) -> None:
        super()._render_dashboard()

        if self.session is None:
            return

        sidebar = self.winfo_children()[0]

        self.backups_nav = ctk.CTkButton(
            sidebar,
            text=self.t("backups"),
            anchor="w",
            height=42,
            fg_color=(
                CARD_BG
                if self.current_view == "backups"
                else "transparent"
            ),
            hover_color=CARD_BG,
            command=self._show_backups_view,
        )
        self.backups_nav.pack(
            fill="x",
            padx=12,
            pady=3,
        )

        if self.current_view == "backups":
            self._show_backups_view()

    def _show_backups_view(self) -> None:
        if self.session is None or self.workspace is None:
            return

        self.current_view = "backups"

        self.credentials_nav.configure(
            fg_color="transparent"
        )
        self.generator_nav.configure(
            fg_color="transparent"
        )
        self.backups_nav.configure(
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
            text=self.t("backups"),
            font=ctk.CTkFont(
                size=25,
                weight="bold",
            ),
            text_color=TEXT,
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text=self.t("backups_subtitle"),
            font=ctk.CTkFont(size=13),
            text_color=MUTED,
        ).pack(
            anchor="w",
            pady=(5, 0),
        )

        self._create_status_label()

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
            text=self.t("backup_restore_warning"),
            text_color="#D7B97A",
            font=ctk.CTkFont(size=12),
            justify="left",
            wraplength=650,
        ).pack(
            anchor="w",
            pady=(0, 25),
        )

        self._backup_action(
            content,
            "create_backup",
            "create_backup_hint",
            self._create_backup,
            primary=True,
        )

        self._backup_action(
            content,
            "verify_backup",
            "verify_backup_hint",
            self._verify_backup,
        )

        self._backup_action(
            content,
            "restore_backup",
            "restore_backup_hint",
            self._restore_backup,
        )

        ctk.CTkLabel(
            content,
            text=(
                f"{self.t('vault_file')}: "
                f"{self.session.path.name}"
            ),
            text_color=MUTED,
            font=ctk.CTkFont(size=11),
        ).pack(
            anchor="w",
            pady=(25, 0),
        )

    def _backup_action(
        self,
        parent,
        title_key: str,
        hint_key: str,
        command,
        primary: bool = False,
    ) -> None:
        row = ctk.CTkFrame(
            parent,
            fg_color=CARD_BG,
            corner_radius=10,
            border_width=1,
            border_color=BORDER,
        )
        row.pack(
            fill="x",
            pady=7,
        )

        details = ctk.CTkFrame(
            row,
            fg_color="transparent",
        )
        details.pack(
            side="left",
            fill="both",
            expand=True,
            padx=16,
            pady=14,
        )

        ctk.CTkLabel(
            details,
            text=self.t(title_key),
            text_color=TEXT,
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
        ).pack(anchor="w")

        ctk.CTkLabel(
            details,
            text=self.t(hint_key),
            text_color=MUTED,
            font=ctk.CTkFont(size=11),
            justify="left",
            wraplength=430,
        ).pack(
            anchor="w",
            pady=(5, 0),
        )

        ctk.CTkButton(
            row,
            text=self.t(title_key),
            width=185,
            height=40,
            command=command,
            fg_color=ACCENT if primary else "#263850",
            hover_color=ACCENT_HOVER if primary else "#344D6B",
        ).pack(
            side="right",
            padx=15,
            pady=14,
        )

    def _create_backup(self) -> None:
        if self.session is None:
            return

        selected_path = filedialog.asksaveasfilename(
            parent=self,
            title=self.t("create_backup"),
            defaultextension=".lpvbackup",
            initialfile="local-keyrack-backup.lpvbackup",
            filetypes=[
                ("LOCAL KEYRACK Backup", "*.lpvbackup"),
                ("All files", "*.*"),
            ],
        )

        if not selected_path:
            return

        try:
            create_backup(
                self.session.path,
                Path(selected_path),
            )

        except BackupError:
            self._notify(self.t("backup_storage_error"))
            return

        self._notify(self.t("backup_created"))

    def _select_backup_file(self) -> Path | None:
        selected_path = filedialog.askopenfilename(
            parent=self,
            title=self.t("backup_select_file"),
            filetypes=[
                ("LOCAL KEYRACK Backup", "*.lpvbackup"),
                ("All files", "*.*"),
            ],
        )

        if not selected_path:
            return None

        return Path(selected_path)

    def _ask_master_password(self, callback) -> None:
        dialog = ctk.CTkToplevel(self)
        dialog.title(self.t("backup_password_title"))
        dialog.geometry("440x245")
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
            text=self.t("backup_password_title"),
            font=ctk.CTkFont(
                size=19,
                weight="bold",
            ),
            text_color=TEXT,
        ).pack(anchor="w")

        ctk.CTkLabel(
            frame,
            text=self.t("backup_password_hint"),
            font=ctk.CTkFont(size=12),
            text_color=MUTED,
        ).pack(
            anchor="w",
            pady=(5, 16),
        )

        password_entry = ctk.CTkEntry(
            frame,
            height=42,
            show="•",
            placeholder_text=self.t("master_password"),
        )
        password_entry.pack(fill="x")

        error_label = ctk.CTkLabel(
            frame,
            text="",
            text_color="#E88787",
            font=ctk.CTkFont(size=11),
        )
        error_label.pack(
            anchor="w",
            pady=(7, 0),
        )

        def submit() -> None:
            password = password_entry.get()

            if not password:
                error_label.configure(
                    text=self.t("missing_password")
                )
                return

            password_entry.delete(0, "end")
            dialog.destroy()

            callback(password)

        buttons = ctk.CTkFrame(
            frame,
            fg_color="transparent",
        )
        buttons.pack(
            side="bottom",
            fill="x",
            pady=(12, 0),
        )

        ctk.CTkButton(
            buttons,
            text=self.t("cancel"),
            command=dialog.destroy,
            width=110,
            fg_color=CARD_BG,
            hover_color=BORDER,
        ).pack(
            side="right",
            padx=(8, 0),
        )

        ctk.CTkButton(
            buttons,
            text=self.t("continue"),
            command=submit,
            width=125,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
        ).pack(side="right")

        password_entry.bind(
            "<Return>",
            lambda _event: submit(),
        )
        password_entry.focus_set()

    def _verify_backup(self) -> None:
        backup_path = self._select_backup_file()

        if backup_path is None:
            return

        def verify(password: str) -> None:
            try:
                verify_backup(
                    backup_path,
                    password,
                )

            except BackupError:
                self._notify(self.t("backup_invalid"))
                return

            self._notify(self.t("backup_verified"))

        self._ask_master_password(verify)

    def _restore_backup(self) -> None:
        backup_path = self._select_backup_file()

        if backup_path is None:
            return

        selected_destination = filedialog.asksaveasfilename(
            parent=self,
            title=self.t("backup_select_destination"),
            defaultextension=".lpv",
            initialfile="restored-vault.lpv",
            filetypes=[
                ("LOCAL KEYRACK Vault", "*.lpv"),
                ("All files", "*.*"),
            ],
        )

        if not selected_destination:
            return

        destination = Path(
            selected_destination
        ).expanduser().resolve()

        if destination.exists():
            self._notify(
                self.t("backup_destination_exists")
            )
            return

        if (
            self.session is not None
            and destination == self.session.path
        ):
            self._notify(
                self.t("backup_destination_exists")
            )
            return

        def restore(password: str) -> None:
            try:
                restored_path = restore_backup(
                    backup_path,
                    destination,
                    password,
                )

                new_session = Vault.open(
                    restored_path,
                    password,
                )

            except (BackupError, VaultError):
                self._notify(self.t("backup_invalid"))
                return

            if self.session is not None:
                self.session.close()

            self.session = new_session
            self.vault_path = restored_path
            self.entries = self.session.entries
            self.selected_entry_id = None
            self.password_visible = False
            self.generated_password = ""
            self.current_view = "credentials"

            self._render_dashboard()
            self._notify(self.t("backup_restored"))

        self._ask_master_password(restore)


def main() -> None:
    app = BackupEnabledApp()
    app.mainloop()


if __name__ == "__main__":
    main()