"""Non-blocking toast notifications.

A small stack of cards anchored to the bottom-right of the window:
success / error / warning / info kinds with consistent colors,
slide-in animation, a close button, optional action button (e.g.
Retry), and automatic dismissal. Toasts never block the interface
(no modal grabs) and never raise into caller code.
"""

import customtkinter as ctk

from theme import COLORS, FONT

_KINDS = {
    "success": (COLORS["success"], "✓ Success"),
    "error": (COLORS["error"], "× Error"),
    "warning": (COLORS["warning"], "! Warning"),
    "info": (COLORS["primary"], "i Info"),
}
_DEFAULT_MS = {"success": 4000, "info": 4000, "warning": 5500, "error": 6500}
_MAX_VISIBLE = 4
_WIDTH = 340


class ToastManager:
    """Owns the toast stack for one App window."""

    def __init__(self, app):
        self.app = app
        self._cards = []  # list of (frame, timer_id)
        self._holder = ctk.CTkFrame(app, fg_color="transparent")
        self._holder.place(relx=1.0, rely=1.0, anchor="se", x=-16, y=-2000)
        self._hidden_y = -2000
        self._anim_id = None

    # --------------------------------------------------------------
    def show(self, kind, message, duration_ms=None, retry_label=None,
             action_cmd=None):
        """Display a toast. `kind` is success/error/warning/info."""
        try:
            self._show(kind, str(message), duration_ms, retry_label,
                       action_cmd)
        except Exception:
            pass  # notifications must never break the caller

    def _show(self, kind, message, duration_ms, retry_label, action_cmd):
        color, title = _KINDS.get(kind, _KINDS["info"])
        if duration_ms is None:
            duration_ms = _DEFAULT_MS.get(kind, 4000)

        # Cap the stack: drop the oldest cards first.
        while len(self._cards) >= _MAX_VISIBLE:
            old_frame, old_timer = self._cards.pop(0)
            self._cancel(old_timer)
            old_frame.destroy()

        card = ctk.CTkFrame(
            self._holder, fg_color=COLORS["card"], corner_radius=12,
            border_width=1, border_color=COLORS["border"], width=_WIDTH,
        )
        card.pack(side="bottom", fill="x", pady=(6, 0))

        accent = ctk.CTkFrame(card, fg_color=color, width=6, corner_radius=3)
        accent.place(relx=0, rely=0, relheight=1, x=0, y=0)

        body = ctk.CTkFrame(card, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=(16, 10), pady=10)

        head = ctk.CTkFrame(body, fg_color="transparent")
        head.pack(fill="x")
        ctk.CTkLabel(head, text=title, text_color=color,
                     font=FONT["bold"]).pack(side="left")
        close_btn = ctk.CTkButton(
            head, text="×", width=24, height=24, corner_radius=6,
            fg_color="transparent", hover_color=COLORS["hover"],
            text_color=COLORS["subtext"], font=FONT["bold"],
            command=lambda: self._dismiss(card),
        )
        close_btn.pack(side="right")

        ctk.CTkLabel(body, text=message, text_color=COLORS["text"],
                     font=FONT["body"], anchor="w", justify="left",
                     wraplength=_WIDTH - 48).pack(fill="x", pady=(4, 0))

        timer = None
        if retry_label and action_cmd is not None:
            def _retry():
                self._dismiss(card)
                action_cmd()

            retry_btn = ctk.CTkButton(
                body, text=retry_label, width=84, height=28,
                corner_radius=8, fg_color=COLORS["hover"],
                hover_color=COLORS["primary_hover"],
                text_color=COLORS["text"], font=FONT["small"],
                command=_retry,
            )
            retry_btn.pack(anchor="e", pady=(8, 0))

        self._cards.append((card, timer))
        timer = self.app.after(duration_ms, lambda: self._dismiss(card))
        self._cards[-1] = (card, timer)

        self._slide_in()

    # --------------------------------------------------------------
    def _slide_in(self):
        """Slide the holder from off-screen right into place."""
        if self._anim_id is not None:
            try:
                self.app.after_cancel(self._anim_id)
            except Exception:
                pass
            self._anim_id = None
        steps = 6
        start_x, end_x = 360, -16

        def step(i):
            if i >= steps:
                self._holder.place(relx=1.0, rely=1.0, anchor="se",
                                   x=end_x, y=-16)
                self._anim_id = None
                return
            x = start_x + (end_x - start_x) * (i + 1) / steps
            self._holder.place(relx=1.0, rely=1.0, anchor="se", x=x, y=-16)
            self._anim_id = self.app.after(24, lambda: step(i + 1))

        self._holder.place(relx=1.0, rely=1.0, anchor="se",
                           x=start_x, y=-16)
        step(0)

    def _cancel(self, timer):
        if timer is not None:
            try:
                self.app.after_cancel(timer)
            except Exception:
                pass

    def _dismiss(self, card):
        for index, (frame, timer) in enumerate(list(self._cards)):
            if frame is card:
                self._cancel(timer)
                del self._cards[index]
                break
        try:
            card.destroy()
        except Exception:
            pass
        if not self._cards:
            try:
                self._holder.place(relx=1.0, rely=1.0, anchor="se",
                                   x=-16, y=self._hidden_y)
            except Exception:
                pass
