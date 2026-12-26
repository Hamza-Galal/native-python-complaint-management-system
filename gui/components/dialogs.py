"""Reusable modal dialogs: confirmation and text input.

Both helpers:
- grab focus and keep it inside the dialog until it closes,
- restore focus to the previously focused widget afterwards,
- support Escape to cancel,
- return a plain value (bool / str-or-None) synchronously.
"""

import customtkinter as ctk

from components.buttons import danger_button, ghost_button, primary_button
from theme import COLORS, FONT
from utils import fit_dialog


def _previous_focus(app):
    try:
        return app.focus_get()
    except Exception:
        return None


def _restore_focus(widget):
    if widget is None:
        return
    try:
        if widget.winfo_exists() and widget.winfo_ismapped():
            widget.focus_set()
    except Exception:
        pass


def _base_dialog(app, title):
    dialog = ctk.CTkToplevel(app)
    dialog.title(title)
    dialog.configure(fg_color=COLORS["bg"])
    dialog.transient(app)
    dialog.resizable(False, False)
    return dialog


def _fade_in(dialog):
    """Best-effort gentle fade-in; silently skipped where unsupported."""
    try:
        dialog.attributes("-alpha", 0.0)
        for alpha in (0.35, 0.7, 1.0):
            dialog.attributes("-alpha", alpha)
            dialog.update()
    except Exception:
        pass


def ask_confirm(app, title, message, confirm_label="Confirm",
                cancel_label="Cancel", danger=False):
    """Modal confirmation. Returns True only when confirmed."""
    prev_focus = _previous_focus(app)
    dialog = _base_dialog(app, title)
    result = {"value": False}

    inner = ctk.CTkFrame(dialog, fg_color="transparent")
    inner.pack(fill="both", expand=True, padx=24, pady=20)
    ctk.CTkLabel(inner, text=title, text_color=COLORS["text"],
                 font=FONT["h2"], anchor="w").pack(fill="x")
    ctk.CTkLabel(inner, text=message, text_color=COLORS["subtext"],
                 font=FONT["body"], anchor="w", justify="left",
                 wraplength=340).pack(fill="x", pady=(8, 18))

    buttons = ctk.CTkFrame(inner, fg_color="transparent")
    buttons.pack(fill="x")

    def finish(value):
        result["value"] = value
        dialog.destroy()

    confirm_factory = danger_button if danger else primary_button
    confirm_btn = confirm_factory(
        buttons, confirm_label, command=lambda: finish(True),
        width=130, height=40)
    confirm_btn.pack(side="right")
    cancel_btn = ghost_button(
        buttons, cancel_label, command=lambda: finish(False),
        width=130, height=40)
    cancel_btn.pack(side="right", padx=(0, 10))

    fit_dialog(dialog, app, 420)
    dialog.grab_set()
    _fade_in(dialog)
    dialog.protocol("WM_DELETE_WINDOW", lambda: finish(False))
    dialog.bind("<Escape>", lambda _e: finish(False))
    # Safe default focus: Cancel (Enter/Space then means "do not
    # proceed" for destructive actions; Tab reaches Confirm).
    cancel_btn.focus_set()
    dialog.wait_window()
    _restore_focus(prev_focus)
    return result["value"]


def ask_text(app, title, prompt, confirm_label="OK", required=True,
             max_length=None):
    """Modal text input. Returns the stripped text, or None on cancel."""
    prev_focus = _previous_focus(app)
    dialog = _base_dialog(app, title)
    result = {"value": None}

    inner = ctk.CTkFrame(dialog, fg_color="transparent")
    inner.pack(fill="both", expand=True, padx=22, pady=20)
    ctk.CTkLabel(inner, text=prompt, text_color=COLORS["text"],
                 font=FONT["body"], anchor="w").pack(fill="x")
    text_box = ctk.CTkTextbox(
        inner, height=120, fg_color=COLORS["input"],
        border_color=COLORS["border"], border_width=1,
        text_color=COLORS["text"], corner_radius=10,
    )
    text_box.pack(fill="x", pady=(6, 6))
    error_label = ctk.CTkLabel(inner, text="", text_color=COLORS["error"],
                               font=FONT["small"], anchor="w")
    error_label.pack(fill="x", pady=(0, 8))

    def finish(value):
        result["value"] = value
        dialog.destroy()

    def on_ok():
        value = text_box.get("1.0", "end").strip()
        if required and not value:
            error_label.configure(text="Please enter some text.")
            try:
                text_box.configure(border_color=COLORS["error"])
            except Exception:
                pass
            text_box.focus_set()
            return
        if max_length is not None and len(value) > max_length:
            error_label.configure(
                text=f"Text must be at most {max_length} characters.")
            try:
                text_box.configure(border_color=COLORS["error"])
            except Exception:
                pass
            text_box.focus_set()
            return
        finish(value)

    buttons = ctk.CTkFrame(inner, fg_color="transparent")
    buttons.pack(fill="x")
    primary_button(buttons, confirm_label, command=on_ok,
                   width=130, height=40).pack(side="left")
    ghost_button(buttons, "Cancel", command=lambda: finish(None),
                 width=120, height=40).pack(side="right")

    fit_dialog(dialog, app, 460)
    dialog.grab_set()
    _fade_in(dialog)
    dialog.protocol("WM_DELETE_WINDOW", lambda: finish(None))
    dialog.bind("<Escape>", lambda _e: finish(None))
    text_box.bind("<Control-Return>", lambda _e: on_ok())
    text_box.focus_set()
    dialog.wait_window()
    _restore_focus(prev_focus)
    return result["value"]
