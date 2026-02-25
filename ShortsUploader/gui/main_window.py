"""
main_window.py - Main upload screen for ShortsUploader.

Dark-themed Tkinter GUI with video selection, metadata form, platform
toggles, upload button, and a real-time status panel.
"""

import os
import json
import logging
import subprocess
import tkinter as tk
from tkinter import filedialog, messagebox

from gui.settings_window import SettingsWindow
from core.credential_manager import load_credentials, key_exists
from core.uploader_manager import start_uploads

logger = logging.getLogger("ShortsUploader.gui")

# ── Theme colours ───────────────────────────────────────────────────────────
BG = "#1e1e2e"
BG_LIGHT = "#2a2a3c"
BG_INPUT = "#33334d"
FG = "#ffffff"
FG_DIM = "#a0a0b8"
ACCENT = "#7c3aed"
ACCENT_HOVER = "#9b5cf6"
SUCCESS = "#22c55e"
ERROR = "#ef4444"
UPLOADING = "#3b82f6"
WAITING = "#6b7280"


def _get_video_duration(path: str) -> float | None:
    """Return video duration in seconds using ffprobe, or None."""
    try:
        result = subprocess.run(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "json", path,
            ],
            capture_output=True, text=True, timeout=10,
        )
        data = json.loads(result.stdout)
        return float(data["format"]["duration"])
    except Exception:
        return None


class MainWindow(tk.Tk):
    """Primary application window."""

    def __init__(self):
        super().__init__()

        self.title("ShortsUploader")
        self.geometry("720x860")
        self.configure(bg=BG)
        self.minsize(640, 780)

        # Try to set icon
        icon_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "assets", "icon.ico",
        )
        if os.path.exists(icon_path):
            try:
                self.iconbitmap(icon_path)
            except tk.TclError:
                pass

        self._video_path: str = ""
        self._platform_vars: dict[str, tk.BooleanVar] = {}
        self._status_labels: dict[str, tk.Label] = {}

        self._build_menu()
        self._build_ui()

        # Warn if encryption key is missing
        if not key_exists():
            logger.info("No secret.key found — first run")

    # ── Menu bar ────────────────────────────────────────────────────────────

    def _build_menu(self):
        menubar = tk.Menu(self, bg=BG_LIGHT, fg=FG, activebackground=ACCENT,
                          activeforeground=FG, borderwidth=0)

        file_menu = tk.Menu(menubar, tearoff=0, bg=BG_LIGHT, fg=FG,
                            activebackground=ACCENT, activeforeground=FG)
        file_menu.add_command(label="Exit", command=self.quit)
        menubar.add_cascade(label="File", menu=file_menu)

        settings_menu = tk.Menu(menubar, tearoff=0, bg=BG_LIGHT, fg=FG,
                                activebackground=ACCENT, activeforeground=FG)
        settings_menu.add_command(label="Credentials", command=self._open_settings)
        menubar.add_cascade(label="Settings", menu=settings_menu)

        help_menu = tk.Menu(menubar, tearoff=0, bg=BG_LIGHT, fg=FG,
                            activebackground=ACCENT, activeforeground=FG)
        help_menu.add_command(label="About", command=self._show_about)
        menubar.add_cascade(label="Help", menu=help_menu)

        self.config(menu=menubar)

    # ── UI layout ───────────────────────────────────────────────────────────

    def _build_ui(self):
        # Scrollable canvas wrapper
        outer = tk.Frame(self, bg=BG)
        outer.pack(fill="both", expand=True)

        canvas = tk.Canvas(outer, bg=BG, highlightthickness=0)
        scrollbar = tk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        self._main_frame = tk.Frame(canvas, bg=BG)

        self._main_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")),
        )
        canvas.create_window((0, 0), window=self._main_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        # Bind mouse wheel
        def _on_mousewheel(event):
            canvas.yview_scroll(-1 * (event.delta // 120 or (1 if event.num == 4 else -1)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        canvas.bind_all("<Button-4>", _on_mousewheel)
        canvas.bind_all("<Button-5>", _on_mousewheel)

        container = self._main_frame
        pad = {"padx": 24, "pady": 4}

        # ── Title ───────────────────────────────────────────────────────────
        tk.Label(
            container, text="ShortsUploader", font=("Segoe UI", 22, "bold"),
            bg=BG, fg=ACCENT,
        ).pack(pady=(18, 2), **{"padx": 24})
        tk.Label(
            container, text="Upload short videos to all platforms at once",
            font=("Segoe UI", 10), bg=BG, fg=FG_DIM,
        ).pack(pady=(0, 12), **{"padx": 24})

        # ── Video selection ─────────────────────────────────────────────────
        vid_frame = tk.Frame(container, bg=BG_LIGHT, bd=0, highlightthickness=1,
                             highlightbackground="#3a3a52")
        vid_frame.pack(fill="x", **pad, pady=(8, 4))

        tk.Label(vid_frame, text="Video File", font=("Segoe UI", 10, "bold"),
                 bg=BG_LIGHT, fg=FG).pack(anchor="w", padx=12, pady=(10, 2))

        btn_row = tk.Frame(vid_frame, bg=BG_LIGHT)
        btn_row.pack(fill="x", padx=12, pady=(0, 4))

        select_btn = tk.Button(
            btn_row, text="Select Video", font=("Segoe UI", 10),
            bg=ACCENT, fg=FG, activebackground=ACCENT_HOVER, activeforeground=FG,
            relief="flat", cursor="hand2", command=self._select_video,
        )
        select_btn.pack(side="left")

        self._file_label = tk.Label(
            btn_row, text="No file selected", font=("Segoe UI", 9),
            bg=BG_LIGHT, fg=FG_DIM, anchor="w",
        )
        self._file_label.pack(side="left", padx=(10, 0), fill="x", expand=True)

        self._duration_label = tk.Label(
            vid_frame, text="", font=("Segoe UI", 9), bg=BG_LIGHT, fg=FG_DIM,
        )
        self._duration_label.pack(anchor="w", padx=12, pady=(0, 10))

        # ── Form fields ────────────────────────────────────────────────────
        form_frame = tk.Frame(container, bg=BG_LIGHT, bd=0, highlightthickness=1,
                              highlightbackground="#3a3a52")
        form_frame.pack(fill="x", **pad, pady=(8, 4))

        tk.Label(form_frame, text="Title", font=("Segoe UI", 10, "bold"),
                 bg=BG_LIGHT, fg=FG).pack(anchor="w", padx=12, pady=(10, 2))
        self._title_entry = tk.Entry(
            form_frame, font=("Segoe UI", 10), bg=BG_INPUT, fg=FG,
            insertbackground=FG, relief="flat", highlightthickness=1,
            highlightcolor=ACCENT, highlightbackground="#3a3a52",
        )
        self._title_entry.pack(fill="x", padx=12, pady=(0, 6), ipady=4)

        tk.Label(form_frame, text="Description", font=("Segoe UI", 10, "bold"),
                 bg=BG_LIGHT, fg=FG).pack(anchor="w", padx=12, pady=(4, 2))
        self._desc_text = tk.Text(
            form_frame, font=("Segoe UI", 10), bg=BG_INPUT, fg=FG,
            insertbackground=FG, relief="flat", height=4,
            highlightthickness=1, highlightcolor=ACCENT,
            highlightbackground="#3a3a52",
        )
        self._desc_text.pack(fill="x", padx=12, pady=(0, 6))

        tk.Label(form_frame, text="Tags / Hashtags (comma-separated)",
                 font=("Segoe UI", 10, "bold"), bg=BG_LIGHT, fg=FG,
                 ).pack(anchor="w", padx=12, pady=(4, 2))
        self._tags_entry = tk.Entry(
            form_frame, font=("Segoe UI", 10), bg=BG_INPUT, fg=FG,
            insertbackground=FG, relief="flat", highlightthickness=1,
            highlightcolor=ACCENT, highlightbackground="#3a3a52",
        )
        self._tags_entry.pack(fill="x", padx=12, pady=(0, 12), ipady=4)

        # ── Platform toggles ───────────────────────────────────────────────
        plat_frame = tk.Frame(container, bg=BG_LIGHT, bd=0, highlightthickness=1,
                              highlightbackground="#3a3a52")
        plat_frame.pack(fill="x", **pad, pady=(8, 4))

        tk.Label(plat_frame, text="Platforms", font=("Segoe UI", 10, "bold"),
                 bg=BG_LIGHT, fg=FG).pack(anchor="w", padx=12, pady=(10, 6))

        toggle_row = tk.Frame(plat_frame, bg=BG_LIGHT)
        toggle_row.pack(fill="x", padx=12, pady=(0, 12))

        platforms = [
            ("YouTube Shorts", "\u25B6"),
            ("Facebook Reels", "\U0001F310"),
            ("Instagram Reels", "\U0001F4F7"),
            ("TikTok", "\u266B"),
        ]

        for name, icon in platforms:
            var = tk.BooleanVar(value=True)
            self._platform_vars[name] = var
            cb = tk.Checkbutton(
                toggle_row, text=f" {icon}  {name}", variable=var,
                font=("Segoe UI", 10), bg=BG_LIGHT, fg=FG,
                selectcolor=BG_INPUT, activebackground=BG_LIGHT,
                activeforeground=FG, highlightthickness=0,
                anchor="w",
            )
            cb.pack(anchor="w", pady=2)

        # ── Upload button ───────────────────────────────────────────────────
        self._upload_btn = tk.Button(
            container, text="\U0001F680  Upload to All",
            font=("Segoe UI", 14, "bold"), bg=ACCENT, fg=FG,
            activebackground=ACCENT_HOVER, activeforeground=FG,
            relief="flat", cursor="hand2", command=self._start_upload,
        )
        self._upload_btn.pack(fill="x", padx=24, pady=(14, 8), ipady=8)

        # ── Status panel ────────────────────────────────────────────────────
        status_frame = tk.Frame(container, bg=BG_LIGHT, bd=0, highlightthickness=1,
                                highlightbackground="#3a3a52")
        status_frame.pack(fill="x", **pad, pady=(8, 18))

        tk.Label(status_frame, text="Upload Status",
                 font=("Segoe UI", 10, "bold"), bg=BG_LIGHT, fg=FG,
                 ).pack(anchor="w", padx=12, pady=(10, 6))

        for name, _ in platforms:
            row = tk.Frame(status_frame, bg=BG_LIGHT)
            row.pack(fill="x", padx=12, pady=3)

            lbl = tk.Label(
                row, text=f"\u2B24  {name}  —  waiting",
                font=("Segoe UI", 9), bg=BG_LIGHT, fg=WAITING, anchor="w",
            )
            lbl.pack(side="left", fill="x", expand=True)
            self._status_labels[name] = lbl

        # Bottom spacer
        tk.Frame(status_frame, bg=BG_LIGHT, height=10).pack()

    # ── Callbacks ───────────────────────────────────────────────────────────

    def _select_video(self):
        filetypes = [
            ("Video files", "*.mp4 *.mov *.avi *.mkv"),
            ("All files", "*.*"),
        ]
        path = filedialog.askopenfilename(
            title="Select a short video", filetypes=filetypes,
        )
        if not path:
            return
        self._video_path = path
        self._file_label.config(text=os.path.basename(path))

        duration = _get_video_duration(path)
        if duration is not None:
            if duration > 50:
                self._duration_label.config(
                    text=f"\u26A0  Duration: {duration:.1f}s (over 50 s — may not qualify as a Short)",
                    fg="#facc15",
                )
            else:
                self._duration_label.config(
                    text=f"\u2713  Duration: {duration:.1f}s", fg=SUCCESS,
                )
        else:
            self._duration_label.config(
                text="Could not detect duration (ffprobe not found?)", fg=FG_DIM,
            )

    def _start_upload(self):
        if not self._video_path:
            messagebox.showwarning("No video", "Please select a video file first.")
            return

        selected = [p for p, var in self._platform_vars.items() if var.get()]
        if not selected:
            messagebox.showwarning("No platforms", "Please select at least one platform.")
            return

        title = self._title_entry.get().strip()
        description = self._desc_text.get("1.0", "end-1c").strip()
        tags = [t.strip() for t in self._tags_entry.get().split(",") if t.strip()]

        if not title:
            messagebox.showwarning("Missing title", "Please enter a video title.")
            return

        # Reset status labels
        for name, lbl in self._status_labels.items():
            if name in selected:
                lbl.config(text=f"\u2B24  {name}  —  waiting", fg=WAITING)
            else:
                lbl.config(text=f"\u2B24  {name}  —  skipped", fg=FG_DIM)

        credentials = load_credentials()

        # Disable button during upload
        self._upload_btn.config(state="disabled", text="Uploading…")
        logger.info("Starting upload to: %s", ", ".join(selected))

        start_uploads(
            video_path=self._video_path,
            title=title,
            description=description,
            tags=tags,
            platforms=selected,
            credentials=credentials,
            status_callback=self._on_status_update,
        )

    def _on_status_update(self, result: dict):
        """Called from uploader threads — schedule UI update on main thread."""
        self.after(0, self._apply_status, result)

    def _apply_status(self, result: dict):
        platform = result.get("platform", "")
        status = result.get("status", "")
        message = result.get("message", "")
        url = result.get("url", "")

        lbl = self._status_labels.get(platform)
        if not lbl:
            return

        if status == "uploading":
            lbl.config(
                text=f"\u25CF  {platform}  —  uploading…",
                fg=UPLOADING,
            )
        elif status == "success":
            text = f"\u2705  {platform}  —  success"
            if url:
                text += f"  ({url})"
            lbl.config(text=text, fg=SUCCESS)
        elif status == "failed":
            lbl.config(
                text=f"\u274C  {platform}  —  failed: {message}",
                fg=ERROR,
            )

        # Re-enable button if all done
        all_done = all(
            self._status_labels[p].cget("fg") in (SUCCESS, ERROR, FG_DIM)
            for p in self._platform_vars
        )
        if all_done:
            self._upload_btn.config(state="normal", text="\U0001F680  Upload to All")

    def _open_settings(self):
        SettingsWindow(self)

    def _show_about(self):
        messagebox.showinfo(
            "About ShortsUploader",
            "ShortsUploader v1.0\n\n"
            "Multi-platform short video uploader.\n"
            "Upload to YouTube Shorts, Facebook Reels,\n"
            "Instagram Reels, and TikTok in one click.\n\n"
            "Built with Python & Tkinter.",
        )
