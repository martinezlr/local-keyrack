"""desktop interface for LOCAL KEYRACK."""

from __future__ import annotations

import time
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from . import (
    Vault,
    VaultError,
    VaultExistsError,
    VaultLockedError,
    VaultValidationError,
)
from .clipboard import ClipboardManager
from .i18n import translate
from .password_generator import generate_password

WINDOW_BG = "#0B1020"
PANEL_BG = "#121B2B"
CARD_BG = "#182438"
BORDER = "#29374D"
ACCENT = "#3978D8"
ACCENT_HOVER = "#2862B8"
TEXT = "#F3F4F6"
MUTED = "#9CA3AF"
DANGER = "#A94A50"

IDLE_TIMEOUT_SECONDS = 300
IDLE_CHECK_INTERVAL_MS = 5000


class VaultApp(ctk.CTk):
    def __init__(self) -> None:
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        super().__init__()

        self.title("LOCAL KEYRACK")
        self.geometry("1120x740")
        self.minsize(900, 600)
        self.configure(fg_color=WINDOW_BG)

        self.language = "es"
        self.session = None
        self.vault_path: Path | None = None

        self.entries: list[dict] = []
        self.selected_entry_id: str | None = None
        self.password_visible = False

        self.search_var = ctk.StringVar(value="")
        self._last_activity = time.monotonic()

        self.clipboard_manager = ClipboardManager(
            self,
            timeout_ms=15_000,
        )

        self.current_view = "credentials"
        self.workspace = None
        self.status_label = None
        self.generated_password = ""

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.bind_all("<KeyPress>", self._record_activity, add="+")
        self.bind_all("<ButtonPress>", self._record_activity, add="+")

        self._render_home()
        self.after(IDLE_CHECK_INTERVAL_MS, self._check_idle)

    def t(self, key: str) -> str:
        return translate(self.language, key)

    def _record_activity(self, _event=None) -> None:
        if self.session is not None:
            self._last_activity = time.monotonic()

    def _check_idle(self) -> None:
        if self.session is not None:
            elapsed = time.monotonic() - self._last_activity

            if elapsed >= IDLE_TIMEOUT_SECONDS:
                self._lock_vault(idle=True)

        try:
            self.after(IDLE_CHECK_INTERVAL_MS, self._check_idle)
        except RuntimeError:
            pass

    def _clear_window(self) -> None:
        for widget in self.winfo_children():
            widget.destroy()

        self.workspace = None
        self.status_label = None

    def _clear_workspace(self) -> None:
        if self.workspace is None:
            return

        for widget in self.workspace.winfo_children():
            widget.destroy()

        self.status_label = None

    def _notify(self, message: str) -> None:
        if self.status_label is not None:
            try:
                self.status_label.configure(text=message)
            except Exception:
                pass

    def _copy_to_clipboard(self, value: str) -> None:
        try:
            self.clipboard_manager.copy(value)
            self._notify(self.t("copied"))
        except Exception:
            self._notify(self.t("clipboard_error"))

    def _language_menu(self, parent, fill: bool = False) -> None:
        selected = "Español" if self.language == "es" else "English"

        menu = ctk.CTkOptionMenu(
            parent,
            values=["Español", "English"],
            command=self._change_language,
            width=135,
            height=34,
        )

        menu.set(selected)

        if fill:
            menu.pack(fill="x", pady=(0, 9))
        else:
            menu.pack(side="right", padx=8)

    def _change_language(self, selected: str) -> None:
        self.language = "es" if selected == "Español" else "en"

        if self.session is not None:
            self._render_dashboard()
        else:
            self._render_home()

    def _render_home(self, notice: str | None = None) -> None:
        self._clear_window()

        page = ctk.CTkFrame(self, fg_color="transparent")
        page.pack(fill="both", expand=True, padx=30, pady=25)

        header = ctk.CTkFrame(page, fg_color="transparent")
        header.pack(fill="x", pady=(0, 20))

        ctk.CTkLabel(
            header,
            text=self.t("app_title"),
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=TEXT,
        ).pack(side="left")

        self._language_menu(header)

        card = ctk.CTkFrame(
            page,
            width=510,
            height=390,
            corner_radius=18,
            fg_color=PANEL_BG,
            border_width=1,
            border_color=BORDER,
        )
        card.place(relx=0.5, rely=0.51, anchor="center")
        card.pack_propagate(False)

        ctk.CTkLabel(
            card,
            text=self.t("welcome"),
            font=ctk.CTkFont(size=14),
            text_color=MUTED,
        ).pack(pady=(48, 8))

        ctk.CTkLabel(
            card,
            text=self.t("subtitle"),
            font=ctk.CTkFont(size=13),
            text_color=MUTED,
        ).pack(pady=(0, 28))

        if notice:
            ctk.CTkLabel(
                card,
                text=notice,
                text_color="#E7B76B",
                font=ctk.CTkFont(size=12),
                wraplength=410,
            ).pack(pady=(0, 12))

        ctk.CTkButton(
            card,
            text=self.t("create_vault"),
            height=44,
            width=350,
            command=self._create_vault,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
        ).pack(pady=8)

        ctk.CTkButton(
            card,
            text=self.t("open_vault"),
            height=44,
            width=350,
            command=self._open_vault,
            fg_color=CARD_BG,
            hover_color=BORDER,
            border_width=1,
            border_color=BORDER,
        ).pack(pady=8)

        if self.vault_path is not None and self.vault_path.is_file():
            ctk.CTkLabel(
                card,
                text=f"{self.t('recent_vault')}: {self.vault_path.name}",
                font=ctk.CTkFont(size=11),
                text_color=MUTED,
            ).pack(pady=(18, 5))

            ctk.CTkButton(
                card,
                text=self.t("unlock_last"),
                height=38,
                width=350,
                command=lambda: self._show_master_dialog(
                    "open",
                    self.vault_path,
                ),
                fg_color=CARD_BG,
                hover_color=BORDER,
            ).pack(pady=4)

    def _create_vault(self) -> None:
        selected_path = filedialog.asksaveasfilename(
            parent=self,
            title=self.t("create_dialog"),
            defaultextension=".lpv",
            initialfile="personal-vault.lpv",
            filetypes=[
                ("LOCAL KEYRACK", "*.lpv"),
                ("All files", "*.*"),
            ],
        )

        if selected_path:
            self._show_master_dialog("create", Path(selected_path))

    def _open_vault(self) -> None:
        selected_path = filedialog.askopenfilename(
            parent=self,
            title=self.t("open_dialog"),
            filetypes=[
                ("LOCAL KEYRACK", "*.lpv"),
                ("All files", "*.*"),
            ],
        )

        if selected_path:
            self._show_master_dialog("open", Path(selected_path))

    def _show_master_dialog(self, mode: str, path: Path) -> None:
        creating = mode == "create"

        dialog = ctk.CTkToplevel(self)
        dialog.title(
            self.t("create_dialog")
            if creating
            else self.t("open_dialog")
        )
        dialog.geometry("480x390" if creating else "480x300")
        dialog.resizable(False, False)
        dialog.transient(self)
        dialog.grab_set()

        frame = ctk.CTkFrame(dialog, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=28, pady=22)

        ctk.CTkLabel(
            frame,
            text=self.t("create_dialog") if creating else self.t("open_dialog"),
            font=ctk.CTkFont(size=21, weight="bold"),
            text_color=TEXT,
        ).pack(anchor="w", pady=(0, 5))

        ctk.CTkLabel(
            frame,
            text=path.name,
            text_color=MUTED,
            font=ctk.CTkFont(size=11),
        ).pack(anchor="w", pady=(0, 20))

        ctk.CTkLabel(
            frame,
            text=self.t("master_password"),
            text_color=TEXT,
        ).pack(anchor="w", pady=(0, 7))

        password_entry = ctk.CTkEntry(
            frame,
            height=42,
            show="•",
            placeholder_text=self.t("master_password"),
        )
        password_entry.pack(fill="x")

        confirm_entry = None

        if creating:
            ctk.CTkLabel(
                frame,
                text=self.t("confirm_password"),
                text_color=TEXT,
            ).pack(anchor="w", pady=(16, 7))

            confirm_entry = ctk.CTkEntry(
                frame,
                height=42,
                show="•",
                placeholder_text=self.t("confirm_password"),
            )
            confirm_entry.pack(fill="x")

            ctk.CTkLabel(
                frame,
                text=self.t("password_hint"),
                text_color=MUTED,
                font=ctk.CTkFont(size=11),
            ).pack(anchor="w", pady=(8, 0))

        error_label = ctk.CTkLabel(
            frame,
            text="",
            text_color="#E88787",
            wraplength=400,
            font=ctk.CTkFont(size=12),
        )
        error_label.pack(anchor="w", pady=(10, 0))

        buttons = ctk.CTkFrame(frame, fg_color="transparent")
        buttons.pack(side="bottom", fill="x", pady=(15, 0))

        def submit() -> None:
            password = password_entry.get()

            if not password:
                error_label.configure(text=self.t("missing_password"))
                return

            if creating:
                confirmation = confirm_entry.get()

                if password != confirmation:
                    error_label.configure(text=self.t("passwords_differ"))
                    return

                if len(password) < 12:
                    error_label.configure(text=self.t("weak_password"))
                    return

            try:
                if creating:
                    new_session = Vault.create(path, password)
                else:
                    new_session = Vault.open(path, password)

            except VaultExistsError:
                error_label.configure(text=self.t("vault_exists"))
                password_entry.delete(0, "end")

                if confirm_entry is not None:
                    confirm_entry.delete(0, "end")

                return

            except VaultValidationError:
                error_label.configure(text=self.t("weak_password"))
                password_entry.delete(0, "end")
                return

            except VaultError:
                error_label.configure(text=self.t("invalid_vault"))
                password_entry.delete(0, "end")

                if confirm_entry is not None:
                    confirm_entry.delete(0, "end")

                return

            except Exception:
                error_label.configure(text=self.t("operation_failed"))
                password_entry.delete(0, "end")

                if confirm_entry is not None:
                    confirm_entry.delete(0, "end")

                return

            password_entry.delete(0, "end")

            if confirm_entry is not None:
                confirm_entry.delete(0, "end")

            self.session = new_session
            self.vault_path = path
            self.selected_entry_id = None
            self.password_visible = False
            self.current_view = "credentials"
            self._last_activity = time.monotonic()

            dialog.destroy()
            self._render_dashboard()

        ctk.CTkButton(
            buttons,
            text=self.t("cancel"),
            command=dialog.destroy,
            fg_color=CARD_BG,
            hover_color=BORDER,
            width=120,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            buttons,
            text=self.t("continue"),
            command=submit,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            width=140,
        ).pack(side="right")

        password_entry.bind("<Return>", lambda _event: submit())
        password_entry.focus_set()

    def _render_dashboard(self) -> None:
        self._clear_window()

        if self.session is None:
            self._render_home()
            return

        self.entries = self.session.entries

        if self.selected_entry_id is None and self.entries:
            self.selected_entry_id = self.entries[0]["id"]

        sidebar = ctk.CTkFrame(
            self,
            width=225,
            fg_color=PANEL_BG,
            corner_radius=0,
        )
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        ctk.CTkLabel(
            sidebar,
            text=self.t("app_title"),
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=TEXT,
            wraplength=185,
        ).pack(anchor="w", padx=22, pady=(28, 28))

        self.credentials_nav = ctk.CTkButton(
            sidebar,
            text=self.t("credentials"),
            anchor="w",
            height=42,
            fg_color=CARD_BG if self.current_view == "credentials" else "transparent",
            hover_color=CARD_BG,
            command=self._show_credentials_view,
        )
        self.credentials_nav.pack(fill="x", padx=12, pady=3)

        self.generator_nav = ctk.CTkButton(
            sidebar,
            text=self.t("generator"),
            anchor="w",
            height=42,
            fg_color=CARD_BG if self.current_view == "generator" else "transparent",
            hover_color=CARD_BG,
            command=self._show_generator_view,
        )
        self.generator_nav.pack(fill="x", padx=12, pady=3)

        bottom_controls = ctk.CTkFrame(
            sidebar,
            fg_color="transparent",
        )
        bottom_controls.pack(
            side="bottom",
            fill="x",
            padx=14,
            pady=16,
        )

        self._language_menu(bottom_controls, fill=True)

        ctk.CTkButton(
            bottom_controls,
            text=self.t("lock"),
            height=42,
            fg_color="#3A2832",
            hover_color="#633543",
            command=self._lock_vault,
        ).pack(fill="x")

        self.workspace = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        self.workspace.pack(
            side="left",
            fill="both",
            expand=True,
            padx=24,
            pady=22,
        )

        if self.current_view == "generator":
            self._show_generator_view()
        else:
            self._show_credentials_view()

    def _create_status_label(self) -> None:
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
            sticky="e",
            pady=(0, 5),
        )

    def _show_credentials_view(self) -> None:
        if self.session is None or self.workspace is None:
            return

        self.current_view = "credentials"
        self.credentials_nav.configure(fg_color=CARD_BG)
        self.generator_nav.configure(fg_color="transparent")

        self._clear_workspace()

        self.workspace.grid_columnconfigure(0, weight=1)
        self.workspace.grid_rowconfigure(2, weight=1)

        top = ctk.CTkFrame(
            self.workspace,
            fg_color="transparent",
        )
        top.grid(row=0, column=0, sticky="ew", pady=(0, 5))
        top.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            top,
            text=self.t("credentials"),
            font=ctk.CTkFont(size=25, weight="bold"),
            text_color=TEXT,
        ).grid(row=0, column=0, sticky="w", padx=(0, 20))

        self.search_var = ctk.StringVar(value="")

        search = ctk.CTkEntry(
            top,
            textvariable=self.search_var,
            placeholder_text=self.t("search"),
            height=40,
        )
        search.grid(row=0, column=1, sticky="ew", padx=(0, 12))

        ctk.CTkButton(
            top,
            text=self.t("add_credential"),
            height=40,
            command=self._open_entry_form,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
        ).grid(row=0, column=2)

        self._create_status_label()

        body = ctk.CTkFrame(
            self.workspace,
            fg_color="transparent",
        )
        body.grid(row=2, column=0, sticky="nsew")
        body.grid_columnconfigure(0, weight=0)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        list_panel = ctk.CTkFrame(
            body,
            width=315,
            fg_color=PANEL_BG,
            corner_radius=12,
            border_width=1,
            border_color=BORDER,
        )
        list_panel.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 14),
        )
        list_panel.grid_propagate(False)
        list_panel.grid_rowconfigure(0, weight=1)
        list_panel.grid_columnconfigure(0, weight=1)

        self.entry_list = ctk.CTkScrollableFrame(
            list_panel,
            fg_color="transparent",
        )
        self.entry_list.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=8,
            pady=8,
        )

        self.detail_panel = ctk.CTkFrame(
            body,
            fg_color=PANEL_BG,
            corner_radius=12,
            border_width=1,
            border_color=BORDER,
        )
        self.detail_panel.grid(row=0, column=1, sticky="nsew")

        self.search_var.trace_add(
            "write",
            lambda *_: self._render_entry_list(),
        )

        self._render_entry_list()

    def _show_generator_view(self) -> None:
        if self.session is None or self.workspace is None:
            return

        self.current_view = "generator"
        self.generator_nav.configure(fg_color=CARD_BG)
        self.credentials_nav.configure(fg_color="transparent")

        self._clear_workspace()

        self.workspace.grid_columnconfigure(0, weight=1)
        self.workspace.grid_rowconfigure(2, weight=1)

        header = ctk.CTkFrame(
            self.workspace,
            fg_color="transparent",
        )
        header.grid(row=0, column=0, sticky="ew", pady=(0, 5))

        ctk.CTkLabel(
            header,
            text=self.t("generator"),
            font=ctk.CTkFont(size=25, weight="bold"),
            text_color=TEXT,
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text=self.t("generator_subtitle"),
            font=ctk.CTkFont(size=13),
            text_color=MUTED,
        ).pack(anchor="w", pady=(5, 0))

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
            pady=26,
        )

        self.length_value = 24

        length_header = ctk.CTkFrame(
            content,
            fg_color="transparent",
        )
        length_header.pack(fill="x", pady=(0, 8))

        ctk.CTkLabel(
            length_header,
            text=self.t("password_length"),
            text_color=TEXT,
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(side="left")

        self.length_label = ctk.CTkLabel(
            length_header,
            text="24",
            text_color=TEXT,
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.length_label.pack(side="right")

        length_slider = ctk.CTkSlider(
            content,
            from_=8,
            to=128,
            number_of_steps=120,
            command=self._on_length_change,
        )
        length_slider.set(24)
        length_slider.pack(fill="x", pady=(5, 28))

        ctk.CTkLabel(
            content,
            text=self.t("character_options"),
            text_color=TEXT,
            font=ctk.CTkFont(size=14, weight="bold"),
        ).pack(anchor="w", pady=(0, 10))

        options = ctk.CTkFrame(
            content,
            fg_color="transparent",
        )
        options.pack(fill="x")

        options.grid_columnconfigure(0, weight=1)
        options.grid_columnconfigure(1, weight=1)

        self.generator_options = {
            "lowercase": ctk.BooleanVar(value=True),
            "uppercase": ctk.BooleanVar(value=True),
            "digits": ctk.BooleanVar(value=True),
            "symbols": ctk.BooleanVar(value=True),
            "exclude_ambiguous": ctk.BooleanVar(value=True),
        }

        checkbox_fields = [
            ("lowercase", self.t("lowercase"), 0, 0),
            ("uppercase", self.t("uppercase"), 0, 1),
            ("digits", self.t("digits"), 1, 0),
            ("symbols", self.t("symbols"), 1, 1),
            ("exclude_ambiguous", self.t("exclude_ambiguous"), 2, 0),
        ]

        for key, label, row, column in checkbox_fields:
            checkbox = ctk.CTkCheckBox(
                options,
                text=label,
                variable=self.generator_options[key],
                checkbox_width=20,
                checkbox_height=20,
                text_color=TEXT,
            )
            checkbox.grid(
                row=row,
                column=column,
                sticky="w",
                padx=(0, 15),
                pady=9,
            )

        separator = ctk.CTkFrame(
            content,
            height=1,
            fg_color=BORDER,
        )
        separator.pack(fill="x", pady=24)

        ctk.CTkLabel(
            content,
            text=self.t("generated_password"),
            text_color=TEXT,
            font=ctk.CTkFont(size=13, weight="bold"),
        ).pack(anchor="w", pady=(0, 8))

        result_row = ctk.CTkFrame(
            content,
            fg_color="transparent",
        )
        result_row.pack(fill="x")

        self.generated_entry = ctk.CTkEntry(
            result_row,
            height=44,
            font=ctk.CTkFont(size=13),
            state="disabled",
        )
        self.generated_entry.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 10),
        )

        self.copy_generated_button = ctk.CTkButton(
            result_row,
            text=self.t("copy"),
            width=105,
            height=44,
            command=self._copy_generated_password,
            state="disabled",
            fg_color=CARD_BG,
            hover_color=BORDER,
        )
        self.copy_generated_button.pack(side="right")

        buttons = ctk.CTkFrame(
            content,
            fg_color="transparent",
        )
        buttons.pack(fill="x", pady=(20, 0))

        ctk.CTkButton(
            buttons,
            text=self.t("generate"),
            height=44,
            command=self._generate_password,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
        ).pack(side="left", fill="x", expand=True, padx=(0, 8))

        self.use_generated_button = ctk.CTkButton(
            buttons,
            text=self.t("use_in_credential"),
            height=44,
            command=self._use_generated_password,
            state="disabled",
            fg_color=CARD_BG,
            hover_color=BORDER,
        )
        self.use_generated_button.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(8, 0),
        )

    def _on_length_change(self, value: float) -> None:
        self.length_value = round(value)
        self.length_label.configure(text=str(self.length_value))

    def _generate_password(self) -> None:
        try:
            self.generated_password = generate_password(
                length=self.length_value,
                lowercase=self.generator_options["lowercase"].get(),
                uppercase=self.generator_options["uppercase"].get(),
                digits=self.generator_options["digits"].get(),
                symbols=self.generator_options["symbols"].get(),
                exclude_ambiguous=self.generator_options[
                    "exclude_ambiguous"
                ].get(),
            )

        except ValueError:
            self._notify(self.t("operation_failed"))
            return

        self.generated_entry.configure(state="normal")
        self.generated_entry.delete(0, "end")
        self.generated_entry.insert(0, self.generated_password)
        self.generated_entry.configure(state="disabled")

        self.copy_generated_button.configure(state="normal")
        self.use_generated_button.configure(state="normal")

        self._notify(self.t("password_generated"))

    def _copy_generated_password(self) -> None:
        if not self.generated_password:
            self._notify(self.t("generate_first"))
            return

        self._copy_to_clipboard(self.generated_password)

    def _use_generated_password(self) -> None:
        if not self.generated_password:
            self._notify(self.t("generate_first"))
            return

        self._open_entry_form(
            prefill_password=self.generated_password,
        )

    def _filtered_entries(self) -> list[dict]:
        query = self.search_var.get().strip().casefold()

        if not query:
            return self.entries

        result = []

        for entry in self.entries:
            searchable = " ".join(
                [
                    entry.get("service", ""),
                    entry.get("username", ""),
                    entry.get("category", ""),
                ]
            ).casefold()

            if query in searchable:
                result.append(entry)

        return result

    def _render_entry_list(self) -> None:
        for widget in self.entry_list.winfo_children():
            widget.destroy()

        filtered = self._filtered_entries()
        visible_ids = {entry["id"] for entry in filtered}

        if self.selected_entry_id not in visible_ids:
            self.selected_entry_id = filtered[0]["id"] if filtered else None
            self.password_visible = False

        if not filtered:
            message = (
                self.t("no_credentials")
                if not self.entries
                else self.t("no_results")
            )

            ctk.CTkLabel(
                self.entry_list,
                text=message,
                text_color=MUTED,
                wraplength=240,
            ).pack(anchor="w", padx=8, pady=20)

        for entry in filtered:
            selected = entry["id"] == self.selected_entry_id

            ctk.CTkButton(
                self.entry_list,
                text=(
                    f"{entry['service']}\n"
                    f"{entry['username'] or self.t('username')}"
                ),
                command=lambda entry_id=entry["id"]: self._select_entry(entry_id),
                anchor="w",
                height=64,
                corner_radius=9,
                fg_color="#29466F" if selected else CARD_BG,
                hover_color="#29466F",
                text_color=TEXT,
                font=ctk.CTkFont(size=12),
            ).pack(fill="x", pady=4, padx=3)

        self._render_details()

    def _select_entry(self, entry_id: str) -> None:
        self.selected_entry_id = entry_id
        self.password_visible = False
        self._render_entry_list()

    def _render_details(self) -> None:
        for widget in self.detail_panel.winfo_children():
            widget.destroy()

        selected = next(
            (
                entry
                for entry in self.entries
                if entry["id"] == self.selected_entry_id
            ),
            None,
        )

        if selected is None:
            ctk.CTkLabel(
                self.detail_panel,
                text=self.t("select_credential"),
                text_color=MUTED,
                font=ctk.CTkFont(size=13),
                wraplength=280,
                width=280,
                justify="center",
            ).pack(expand=True, padx=25)
            return

        content = ctk.CTkScrollableFrame(
            self.detail_panel,
            fg_color="transparent",
        )
        content.pack(fill="both", expand=True, padx=17, pady=18)

        ctk.CTkLabel(
            content,
            text=selected["service"],
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=TEXT,
        ).pack(anchor="w", pady=(0, 25))

        self._detail_copy_row(
            content,
            self.t("username"),
            selected["username"],
        )

        password_frame = ctk.CTkFrame(
            content,
            fg_color="transparent",
        )
        password_frame.pack(fill="x", pady=10)

        ctk.CTkLabel(
            password_frame,
            text=self.t("password"),
            text_color=MUTED,
            font=ctk.CTkFont(size=12),
        ).pack(anchor="w")

        password_row = ctk.CTkFrame(
            password_frame,
            fg_color="transparent",
        )
        password_row.pack(fill="x", pady=(5, 0))

        password_value = (
            selected["password"]
            if self.password_visible
            else "••••••••••••"
        )

        ctk.CTkLabel(
            password_row,
            text=password_value,
            text_color=TEXT,
            font=ctk.CTkFont(size=13),
        ).pack(side="left", anchor="w")

        ctk.CTkButton(
            password_row,
            text=self.t("copy"),
            width=80,
            height=30,
            fg_color=CARD_BG,
            hover_color=BORDER,
            command=lambda value=selected["password"]: self._copy_to_clipboard(value),
        ).pack(side="right", padx=(6, 0))

        ctk.CTkButton(
            password_row,
            text=self.t("hide") if self.password_visible else self.t("show"),
            width=90,
            height=30,
            fg_color=CARD_BG,
            hover_color=BORDER,
            command=self._toggle_password,
        ).pack(side="right")

        self._detail_row(content, self.t("url"), selected["url"])
        self._detail_row(content, self.t("category"), selected["category"])
        self._detail_row(content, self.t("notes"), selected["notes"])
        self._detail_row(content, self.t("created"), selected["created_at"])
        self._detail_row(content, self.t("modified"), selected["updated_at"])

        actions = ctk.CTkFrame(content, fg_color="transparent")
        actions.pack(fill="x", pady=(20, 10))

        ctk.CTkButton(
            actions,
            text=self.t("edit"),
            width=115,
            command=lambda: self._open_entry_form(selected),
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            actions,
            text=self.t("delete"),
            width=115,
            command=self._delete_selected,
            fg_color=DANGER,
            hover_color="#82363C",
        ).pack(side="left")

    def _detail_row(self, parent, label: str, value: str) -> None:
        section = ctk.CTkFrame(parent, fg_color="transparent")
        section.pack(fill="x", pady=8)

        ctk.CTkLabel(
            section,
            text=label,
            text_color=MUTED,
            font=ctk.CTkFont(size=12),
        ).pack(anchor="w")

        ctk.CTkLabel(
            section,
            text=value or "—",
            text_color=TEXT,
            font=ctk.CTkFont(size=13),
            justify="left",
            anchor="w",
            wraplength=420,
        ).pack(anchor="w", pady=(4, 0))

    def _detail_copy_row(
        self,
        parent,
        label: str,
        value: str,
    ) -> None:
        section = ctk.CTkFrame(parent, fg_color="transparent")
        section.pack(fill="x", pady=8)

        ctk.CTkLabel(
            section,
            text=label,
            text_color=MUTED,
            font=ctk.CTkFont(size=12),
        ).pack(anchor="w")

        row = ctk.CTkFrame(section, fg_color="transparent")
        row.pack(fill="x", pady=(4, 0))

        ctk.CTkLabel(
            row,
            text=value or "—",
            text_color=TEXT,
            font=ctk.CTkFont(size=13),
            anchor="w",
        ).pack(side="left", fill="x", expand=True)

        if value:
            ctk.CTkButton(
                row,
                text=self.t("copy"),
                width=80,
                height=30,
                fg_color=CARD_BG,
                hover_color=BORDER,
                command=lambda text=value: self._copy_to_clipboard(text),
            ).pack(side="right")

    def _toggle_password(self) -> None:
        self.password_visible = not self.password_visible
        self._render_details()

    def _open_entry_form(
        self,
        entry: dict | None = None,
        prefill_password: str | None = None,
    ) -> None:
        if self.session is None:
            return

        editing = entry is not None

        dialog = ctk.CTkToplevel(self)
        dialog.title(
            self.t("edit_credential")
            if editing
            else self.t("new_credential")
        )
        dialog.geometry("550x690")
        dialog.minsize(480, 600)
        dialog.transient(self)
        dialog.grab_set()

        form = ctk.CTkScrollableFrame(dialog, fg_color="transparent")
        form.pack(fill="both", expand=True, padx=20, pady=18)

        ctk.CTkLabel(
            form,
            text=(
                self.t("edit_credential")
                if editing
                else self.t("new_credential")
            ),
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=TEXT,
        ).pack(anchor="w", pady=(0, 20))

        fields = ("service", "username", "password", "url", "category")
        widgets = {}

        for field in fields:
            ctk.CTkLabel(
                form,
                text=self.t(field),
                text_color=TEXT,
                font=ctk.CTkFont(size=12),
            ).pack(anchor="w", pady=(7, 5))

            widget = ctk.CTkEntry(
                form,
                height=40,
                show="•" if field == "password" else "",
            )
            widget.pack(fill="x", pady=(0, 5))

            if entry is not None:
                widget.insert(0, entry.get(field, ""))
            elif field == "password" and prefill_password:
                widget.insert(0, prefill_password)

            widgets[field] = widget

        ctk.CTkLabel(
            form,
            text=self.t("notes"),
            text_color=TEXT,
            font=ctk.CTkFont(size=12),
        ).pack(anchor="w", pady=(10, 5))

        notes_widget = ctk.CTkTextbox(form, height=110)
        notes_widget.pack(fill="x")

        if entry is not None:
            notes_widget.insert("1.0", entry.get("notes", ""))

        error_label = ctk.CTkLabel(
            form,
            text="",
            text_color="#E88787",
            wraplength=440,
        )
        error_label.pack(anchor="w", pady=10)

        def save() -> None:
            values = {
                field: widget.get()
                for field, widget in widgets.items()
            }

            values["notes"] = notes_widget.get("1.0", "end-1c")
            values["tags"] = list(entry.get("tags", [])) if entry else []

            if not values["service"].strip():
                error_label.configure(text=self.t("service_required"))
                return

            if not values["password"]:
                error_label.configure(text=self.t("password_required"))
                return

            try:
                if editing:
                    self.session.update_entry(entry["id"], values)
                    self.selected_entry_id = entry["id"]
                else:
                    self.selected_entry_id = self.session.add_entry(values)

            except VaultValidationError:
                error_label.configure(text=self.t("operation_failed"))
                return

            except VaultError:
                error_label.configure(text=self.t("operation_failed"))
                self._lock_vault()
                dialog.destroy()
                return

            for widget in widgets.values():
                widget.delete(0, "end")

            notes_widget.delete("1.0", "end")
            dialog.destroy()

            self.password_visible = False
            self.current_view = "credentials"
            self._render_dashboard()

        buttons = ctk.CTkFrame(form, fg_color="transparent")
        buttons.pack(fill="x", pady=(15, 0))

        ctk.CTkButton(
            buttons,
            text=self.t("cancel"),
            command=dialog.destroy,
            fg_color=CARD_BG,
            hover_color=BORDER,
            width=120,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            buttons,
            text=self.t("save"),
            command=save,
            fg_color=ACCENT,
            hover_color=ACCENT_HOVER,
            width=130,
        ).pack(side="right")

    def _refresh_dashboard(self) -> None:
        if self.session is None:
            return

        try:
            self.entries = self.session.entries
        except VaultLockedError:
            self._lock_vault()
            return

        self._render_entry_list()

    def _delete_selected(self) -> None:
        if self.session is None or self.selected_entry_id is None:
            return

        confirmed = messagebox.askyesno(
            self.t("delete"),
            self.t("confirm_delete"),
            parent=self,
        )

        if not confirmed:
            return

        try:
            self.session.delete_entry(self.selected_entry_id)
        except VaultError:
            self._lock_vault()
            return

        self.selected_entry_id = None
        self.password_visible = False
        self._refresh_dashboard()

    def _lock_vault(self, idle: bool = False) -> None:
        self.clipboard_manager.clear_pending_copy()

        if self.session is not None:
            self.session.close()

        self.session = None
        self.entries.clear()
        self.selected_entry_id = None
        self.password_visible = False
        self.generated_password = ""

        notice = (
            self.t("idle_locked")
            if idle
            else self.t("vault_locked")
        )

        self._render_home(notice=notice)

    def _on_close(self) -> None:
        self.clipboard_manager.clear_pending_copy()

        if self.session is not None:
            self.session.close()

        self.session = None
        self.entries.clear()
        self.generated_password = ""
        self.destroy()


def main() -> None:
    app = VaultApp()
    app.mainloop()


if __name__ == "__main__":
    main()