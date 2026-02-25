"""
settings_window.py - Credentials settings screen.

Allows the user to enter, save (encrypted), and test credentials for
each supported platform.
"""

import logging
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

import requests

from core.credential_manager import save_credentials, load_credentials

logger = logging.getLogger("ShortsUploader.settings")

# ── Theme ───────────────────────────────────────────────────────────────────
BG = "#1e1e2e"
BG_LIGHT = "#2a2a3c"
BG_INPUT = "#33334d"
FG = "#ffffff"
FG_DIM = "#a0a0b8"
ACCENT = "#7c3aed"
ACCENT_HOVER = "#9b5cf6"
SUCCESS = "#22c55e"
ERROR = "#ef4444"


class SettingsWindow(tk.Toplevel):
    """Modal-style window for managing platform credentials."""

    def __init__(self, parent: tk.Tk):
        super().__init__(parent)
        self.title("Credentials Settings")
        self.geometry("600x720")
        self.configure(bg=BG)
        self.minsize(520, 640)
        self.transient(parent)
        self.grab_set()

        self._fields: dict[str, tk.Entry | tk.StringVar] = {}
        self._show_vars: dict[str, bool] = {}

        self._build_ui()
        self._load_existing()

    # ── Build UI ────────────────────────────────────────────────────────────

    def _build_ui(self):
        canvas = tk.Canvas(self, bg=BG, highlightthickness=0)
        scrollbar = tk.Scrollbar(self, orient="vertical", command=canvas.yview)
        wrapper = tk.Frame(canvas, bg=BG)

        wrapper.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.create_window((0, 0), window=wrapper, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        def _on_mousewheel(event):
            canvas.yview_scroll(-1 * (event.delta // 120 or (1 if event.num == 4 else -1)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        canvas.bind_all("<Button-4>", _on_mousewheel)
        canvas.bind_all("<Button-5>", _on_mousewheel)

        pad_section = {"padx": 20, "pady": (14, 4)}

        # ── YouTube ─────────────────────────────────────────────────────────
        self._section_label(wrapper, "YouTube", **pad_section)
        self._file_field(wrapper, "youtube_client_secrets",
                         "client_secrets.json path")
        self._test_button(wrapper, "YouTube", self._test_youtube)

        # ── Facebook ────────────────────────────────────────────────────────
        self._section_label(wrapper, "Facebook", **pad_section)
        self._password_field(wrapper, "facebook_access_token", "Page Access Token")
        self._text_field(wrapper, "facebook_page_id", "Page ID")
        self._test_button(wrapper, "Facebook", self._test_facebook)

        # ── Instagram ───────────────────────────────────────────────────────
        self._section_label(wrapper, "Instagram", **pad_section)
        self._text_field(wrapper, "instagram_account_id", "Instagram Account ID")
        note = tk.Label(
            wrapper, text="(Uses the same Facebook Page Access Token above)",
            font=("Segoe UI", 8), bg=BG, fg=FG_DIM,
        )
        note.pack(anchor="w", padx=32, pady=(0, 4))
        self._test_button(wrapper, "Instagram", self._test_instagram)

        # ── TikTok ──────────────────────────────────────────────────────────
        self._section_label(wrapper, "TikTok", **pad_section)
        self._password_field(wrapper, "tiktok_client_key", "Client Key")
        self._password_field(wrapper, "tiktok_client_secret", "Client Secret")
        self._password_field(wrapper, "tiktok_access_token", "Access Token")
        self._test_button(wrapper, "TikTok", self._test_tiktok)

        # ── Save button ────────────────────────────────────────────────────
        save_btn = tk.Button(
            wrapper, text="Save Credentials", font=("Segoe UI", 12, "bold"),
            bg=ACCENT, fg=FG, activebackground=ACCENT_HOVER, activeforeground=FG,
            relief="flat", cursor="hand2", command=self._save,
        )
        save_btn.pack(fill="x", padx=20, pady=(20, 20), ipady=6)

    # ── Field helpers ───────────────────────────────────────────────────────

    def _section_label(self, parent, text, **pack_kw):
        tk.Label(
            parent, text=text, font=("Segoe UI", 12, "bold"),
            bg=BG, fg=ACCENT,
        ).pack(anchor="w", **pack_kw)

    def _text_field(self, parent, key: str, label: str):
        tk.Label(parent, text=label, font=("Segoe UI", 9),
                 bg=BG, fg=FG).pack(anchor="w", padx=32, pady=(6, 1))
        entry = tk.Entry(
            parent, font=("Segoe UI", 10), bg=BG_INPUT, fg=FG,
            insertbackground=FG, relief="flat", highlightthickness=1,
            highlightcolor=ACCENT, highlightbackground="#3a3a52",
        )
        entry.pack(fill="x", padx=32, ipady=3)
        self._fields[key] = entry

    def _password_field(self, parent, key: str, label: str):
        tk.Label(parent, text=label, font=("Segoe UI", 9),
                 bg=BG, fg=FG).pack(anchor="w", padx=32, pady=(6, 1))
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", padx=32)

        entry = tk.Entry(
            row, font=("Segoe UI", 10), bg=BG_INPUT, fg=FG,
            insertbackground=FG, relief="flat", show="*",
            highlightthickness=1, highlightcolor=ACCENT,
            highlightbackground="#3a3a52",
        )
        entry.pack(side="left", fill="x", expand=True, ipady=3)

        self._show_vars[key] = False

        def toggle(e=entry, k=key):
            self._show_vars[k] = not self._show_vars[k]
            e.config(show="" if self._show_vars[k] else "*")
            toggle_btn.config(text="\U0001F648" if self._show_vars[k] else "\U0001F441")

        toggle_btn = tk.Button(
            row, text="\U0001F441", font=("Segoe UI", 10),
            bg=BG_LIGHT, fg=FG, relief="flat", cursor="hand2",
            command=toggle, width=3,
        )
        toggle_btn.pack(side="right", padx=(4, 0))

        self._fields[key] = entry

    def _file_field(self, parent, key: str, label: str):
        tk.Label(parent, text=label, font=("Segoe UI", 9),
                 bg=BG, fg=FG).pack(anchor="w", padx=32, pady=(6, 1))
        row = tk.Frame(parent, bg=BG)
        row.pack(fill="x", padx=32)

        entry = tk.Entry(
            row, font=("Segoe UI", 10), bg=BG_INPUT, fg=FG,
            insertbackground=FG, relief="flat", highlightthickness=1,
            highlightcolor=ACCENT, highlightbackground="#3a3a52",
        )
        entry.pack(side="left", fill="x", expand=True, ipady=3)

        def browse():
            path = filedialog.askopenfilename(
                title=f"Select {label}",
                filetypes=[("JSON files", "*.json"), ("All files", "*.*")],
            )
            if path:
                entry.delete(0, "end")
                entry.insert(0, path)

        browse_btn = tk.Button(
            row, text="Browse", font=("Segoe UI", 9),
            bg=BG_LIGHT, fg=FG, relief="flat", cursor="hand2",
            command=browse,
        )
        browse_btn.pack(side="right", padx=(4, 0))

        self._fields[key] = entry

    def _test_button(self, parent, platform: str, callback):
        btn = tk.Button(
            parent, text=f"Test {platform} Connection",
            font=("Segoe UI", 9), bg=BG_LIGHT, fg=FG,
            activebackground=ACCENT, activeforeground=FG,
            relief="flat", cursor="hand2",
            command=lambda: self._run_test(platform, callback, btn),
        )
        btn.pack(anchor="w", padx=32, pady=(6, 2))

    def _run_test(self, platform: str, callback, btn: tk.Button):
        btn.config(state="disabled", text=f"Testing {platform}…")

        def _inner():
            ok, msg = callback()
            self.after(0, lambda: self._show_test_result(platform, ok, msg, btn))

        threading.Thread(target=_inner, daemon=True).start()

    def _show_test_result(self, platform: str, ok: bool, msg: str, btn: tk.Button):
        btn.config(state="normal", text=f"Test {platform} Connection")
        if ok:
            messagebox.showinfo(f"{platform} Test", f"Success: {msg}")
        else:
            messagebox.showerror(f"{platform} Test", f"Failed: {msg}")

    # ── Load / Save ─────────────────────────────────────────────────────────

    def _load_existing(self):
        data = load_credentials()
        for key, widget in self._fields.items():
            value = data.get(key, "")
            if isinstance(widget, tk.Entry):
                widget.delete(0, "end")
                widget.insert(0, value)

    def _gather(self) -> dict:
        return {key: widget.get().strip() for key, widget in self._fields.items()}

    def _save(self):
        data = self._gather()
        save_credentials(data)
        messagebox.showinfo("Saved", "Credentials saved (encrypted).")
        logger.info("Credentials saved")

    # ── Platform test callbacks ─────────────────────────────────────────────

    def _test_youtube(self) -> tuple[bool, str]:
        import os
        path = self._fields["youtube_client_secrets"].get().strip()
        if not path:
            return False, "client_secrets.json path not set"
        if not os.path.exists(path):
            return False, f"File not found: {path}"
        try:
            import json
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            if "installed" in data or "web" in data:
                return True, "client_secrets.json is valid"
            return False, "JSON does not contain 'installed' or 'web' key"
        except Exception as exc:
            return False, str(exc)

    def _test_facebook(self) -> tuple[bool, str]:
        token = self._fields["facebook_access_token"].get().strip()
        page_id = self._fields["facebook_page_id"].get().strip()
        if not token or not page_id:
            return False, "Access token or page ID missing"
        try:
            resp = requests.get(
                f"https://graph.facebook.com/v18.0/{page_id}",
                params={"access_token": token, "fields": "name"},
                timeout=15,
            )
            if resp.ok:
                name = resp.json().get("name", page_id)
                return True, f"Connected to page: {name}"
            error = resp.json().get("error", {}).get("message", resp.text)
            return False, error
        except Exception as exc:
            return False, str(exc)

    def _test_instagram(self) -> tuple[bool, str]:
        token = self._fields["facebook_access_token"].get().strip()
        ig_id = self._fields["instagram_account_id"].get().strip()
        if not token or not ig_id:
            return False, "Access token or Instagram account ID missing"
        try:
            resp = requests.get(
                f"https://graph.facebook.com/v18.0/{ig_id}",
                params={"access_token": token, "fields": "username"},
                timeout=15,
            )
            if resp.ok:
                username = resp.json().get("username", ig_id)
                return True, f"Connected to @{username}"
            error = resp.json().get("error", {}).get("message", resp.text)
            return False, error
        except Exception as exc:
            return False, str(exc)

    def _test_tiktok(self) -> tuple[bool, str]:
        token = self._fields["tiktok_access_token"].get().strip()
        if not token:
            return False, "Access token missing"
        try:
            resp = requests.get(
                "https://open.tiktokapis.com/v2/user/info/",
                headers={"Authorization": f"Bearer {token}"},
                params={"fields": "display_name"},
                timeout=15,
            )
            if resp.ok:
                data = resp.json().get("data", {}).get("user", {})
                name = data.get("display_name", "OK")
                return True, f"Connected as: {name}"
            error = resp.json().get("error", {}).get("message", resp.text)
            return False, error
        except Exception as exc:
            return False, str(exc)
