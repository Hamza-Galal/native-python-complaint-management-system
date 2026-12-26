"""Top navigation bar: page title, welcome text, role and refresh."""

import customtkinter as ctk

from components.buttons import ghost_button
from theme import COLORS, FONT, ROLE_COLORS


class Topbar(ctk.CTkFrame):
    """Header strip above the content area."""

    def __init__(self, master, app):
        super().__init__(
            master,
            height=72,
            fg_color=COLORS["bg"],
            corner_radius=0,
        )
        self.app = app
        self.pack_propagate(False)

        left = ctk.CTkFrame(self, fg_color="transparent")
        left.pack(side="left", fill="y", padx=(24, 0))

        self.title_label = ctk.CTkLabel(
            left, text="", text_color=COLORS["text"], font=FONT["h1"],
        )
        self.title_label.pack(anchor="w", pady=(14, 0))

        self.subtitle_label = ctk.CTkLabel(
            left, text="", text_color=COLORS["subtext"], font=FONT["small"],
        )
        self.subtitle_label.pack(anchor="w")

        right = ctk.CTkFrame(self, fg_color="transparent")
        right.pack(side="right", fill="y", padx=24)

        self.role_badge = ctk.CTkLabel(
            right, text="", corner_radius=999, padx=12, pady=5,
            font=FONT["bold"],
        )
        self.role_badge.pack(side="right", pady=20)

        self.refresh_button = ghost_button(
            right,   "Refresh" , command=self.app.refresh_current,
            width=100, height=36,
        )
        self.refresh_button.pack(side="right", padx=(0, 12), pady=18)

        self.welcome_label = ctk.CTkLabel(
            right, text="", text_color=COLORS["subtext"], font=FONT["body"],
        )
        self.welcome_label.pack(side="right", padx=(0, 14), pady=20)


    # ------------------------------------------------------------------

    def set_page(self, title, subtitle=""):
        self.title_label.configure(text=title)
        self.subtitle_label.configure(text=subtitle)

    def set_user(self, user):
        name = user.get("name", "")
        role = user.get("role", "")
        self._welcome_name = name
        self.welcome_label.configure(
            text=  "Welcome, {name}" .format(name=name))
        self.role_badge.configure(
            text=role,
            fg_color=ROLE_COLORS.get(role, COLORS["card"]),
            text_color=COLORS["on_primary"],
        )
