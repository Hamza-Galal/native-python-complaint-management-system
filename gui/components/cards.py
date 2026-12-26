"""Dashboard statistic cards."""

import customtkinter as ctk

from theme import COLORS, FONT


class StatCard(ctk.CTkFrame):
    """A rounded card showing one big number with a caption."""

    def __init__(self, master, title, value="—", accent=None, **kwargs):
        super().__init__(
            master,
            fg_color=COLORS["card"],
            corner_radius=18,
            border_width=1,
            border_color=COLORS["border"],
            **kwargs,
        )
        self.accent_color = accent or COLORS["primary"]

        # Accent dot + title
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=18, pady=(16, 0))
        ctk.CTkLabel(
            header, text="●", text_color=self.accent_color,
            font=("Helvetica", 12),
        ).pack(side="left")
        self.title_label = ctk.CTkLabel(
            header, text=title, text_color=COLORS["subtext"],
            font=FONT["body"],
        )
        self.title_label.pack(side="left", padx=6)

        # Big value
        self.value_label = ctk.CTkLabel(
            self, text=str(value), text_color=COLORS["text"],
            font=FONT["value"],
        )
        self.value_label.pack(anchor="w", padx=18, pady=(6, 16))

    def set_value(self, value):
        # Animate real integers up; anything else ("…", floats) is set
        # directly so the displayed value always ends up exact.
        if isinstance(value, int) and not isinstance(value, bool):
            from components.anim import count_up
            count_up(self.value_label, value)
        else:
            self.value_label.configure(text=str(value))

    def set_title(self, title):
        self.title_label.configure(text=title)


class InfoCard(ctk.CTkFrame):
    """A plain rounded container for grouping content."""

    def __init__(self, master, title=None, **kwargs):
        super().__init__(
            master,
            fg_color=COLORS["card"],
            corner_radius=18,
            border_width=1,
            border_color=COLORS["border"],
            **kwargs,
        )
        self.title_label = None
        if title:
            self.title_label = ctk.CTkLabel(
                self, text=title, text_color=COLORS["text"],
                font=FONT["h2"],
            )
            self.title_label.pack(anchor="w", padx=18, pady=(14, 4))
