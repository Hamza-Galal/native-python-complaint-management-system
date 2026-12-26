"""Help & Keyboard Shortcuts view.

Static documentation only (no API calls): every shortcut listed here
is implemented in main.App._bind_shortcuts or the focused view.
"""

import customtkinter as ctk

from theme import COLORS, FONT

_SHORTCUTS = [
    ("Ctrl+1", "Go to your Dashboard"),
    ("Ctrl+2", "Go to Complaints"),
    ("Ctrl+F", "Focus the complaint search box"),
    ("Ctrl+R", "Refresh the current page (reloads its data)"),
    ("Ctrl+N", "New complaint (Customers only)"),
    ("Ctrl+B", "Collapse or expand the sidebar"),
    ("Ctrl+Q", "Exit the application (asks for confirmation first)"),
    ("F11", "Toggle fullscreen"),
    ("Esc", "Leave fullscreen, or close the open dialog"),
    ("Tab / Shift+Tab", "Move focus forward / backward between controls"),
    ("Enter / Space", "Activate the focused button or open the selected row"),
    ("↑ / ↓", "Move between rows in tables and lists"),
    ("Ctrl+A · C · V · X · Z", "Select all, copy, paste, cut, undo in text fields"),
]

_TIPS = [
    "Buttons are disabled while the server is busy, so nothing can "
    "be submitted twice.",
    "Success and error messages appear as small notifications in the "
    "bottom-right corner and disappear on their own.",
    "Destructive actions (deactivating a user, closing a complaint, "
    "and similar) always ask for confirmation first.",
    "After any dialog closes, keyboard focus returns to the control "
    "you were using before.",
    "Shortcuts always respect your role: for example, agents cannot "
    "create complaints with Ctrl+N.",
    "Ctrl+R reloads the current page's data — it never restarts "
    "the application.",
]


class HelpView(ctk.CTkFrame):
    """Documentation page: shortcuts table + usage tips."""

    def __init__(self, master, app):
        super().__init__(master, fg_color=COLORS["bg"], corner_radius=0)
        self.app = app

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=28, pady=(24, 10))
        ctk.CTkLabel(header, text="Help & Keyboard Shortcuts",
                     text_color=COLORS["text"], font=FONT["h1"],
                     anchor="w").pack(anchor="w")
        ctk.CTkLabel(
            header,
            text="Work faster without the mouse. Every shortcut below "
                 "is active in this build.",
            text_color=COLORS["subtext"], font=FONT["body"],
            anchor="w").pack(anchor="w", pady=(4, 0))

        self.scroll = ctk.CTkScrollableFrame(
            self, fg_color="transparent")
        self.scroll.pack(fill="both", expand=True, padx=20, pady=(0, 16))

        self._section("Keyboard shortcuts")
        for keys, description in _SHORTCUTS:
            self._row(keys, description)

        self._section("Good to know")
        for tip in _TIPS:
            ctk.CTkLabel(
                self.scroll, text="•  " + tip,
                text_color=COLORS["text"], font=FONT["body"],
                anchor="w", justify="left", wraplength=900,
            ).pack(fill="x", padx=12, pady=3)

        # Arrow-key scrolling while this page has focus.
        self.bind("<Up>", lambda _e: self._scroll_keys(-3))
        self.bind("<Down>", lambda _e: self._scroll_keys(3))
        self.bind("<Prior>", lambda _e: self._scroll_keys(-10))
        self.bind("<Next>", lambda _e: self._scroll_keys(10))

    # ------------------------------------------------------------------
    def focus_first(self):
        self.focus_set()

    def _scroll_keys(self, units):
        try:
            self.scroll._parent_canvas.yview_scroll(units, "units")
        except Exception:
            pass
        return "break"

    def _section(self, title):
        ctk.CTkLabel(
            self.scroll, text=title, text_color=COLORS["primary"],
            font=FONT["h2"], anchor="w").pack(
            fill="x", padx=12, pady=(16, 8))

    def _row(self, keys, description):
        row = ctk.CTkFrame(self.scroll, fg_color=COLORS["card"],
                           corner_radius=10)
        row.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(
            row, text=keys, text_color=COLORS["on_primary"],
            fg_color=COLORS["primary"], corner_radius=8,
            font=FONT["bold"], width=210, anchor="center",
        ).pack(side="left", padx=10, pady=8)
        ctk.CTkLabel(
            row, text=description, text_color=COLORS["text"],
            font=FONT["body"], anchor="w", justify="left",
            wraplength=640,
        ).pack(side="left", padx=(4, 12), pady=8)
