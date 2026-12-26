"""Application sidebar: branding, role-aware navigation, profile."""

import os

import customtkinter as ctk

from components.buttons import ghost_button
from components.dialogs import ask_confirm
from theme import COLORS, FONT, ROLE_COLORS

ASSETS_DIR = os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "assets")


def load_logo(size=(40, 40)):
    """Load the application logo as a CTkImage (never raises)."""
    from PIL import Image
    path = os.path.join(ASSETS_DIR, "logo.png")
    try:
        image = Image.open(path)
    except Exception:
        # Fallback: plain indigo square so the app still starts.
        image = Image.new("RGBA", (256, 256), (99, 102, 241, 255))
    return ctk.CTkImage(light_image=image, dark_image=image, size=size)


def load_bg_glow(size=(1600, 1000)):
    """Soft-glow backdrop used behind the auth screens (never raises)."""
    from PIL import Image
    path = os.path.join(ASSETS_DIR, "bg_glow.png")
    try:
        image = Image.open(path)
    except Exception:
        image = Image.new("RGB", size, (16, 19, 28))
    return ctk.CTkImage(light_image=image, dark_image=image, size=size)


class Sidebar(ctk.CTkFrame):
    """Left navigation panel shown after login."""

    def __init__(self, master, app):
        super().__init__(
            master,
            width=230,
            fg_color=COLORS["sidebar"],
            corner_radius=0,
        )
        self.app = app
        self.pack_propagate(False)
        self.nav_buttons = {}
        self._nav_labels = {}
        self.collapsed = False
        self._expanded_width = 230
        self._collapsed_width = 88
        self._anim_job = None

        # --- branding ------------------------------------------------
        brand = ctk.CTkFrame(self, fg_color="transparent")
        brand.pack(fill="x", padx=20, pady=(22, 18))
        self.brand_frame = brand
        ctk.CTkLabel(
            brand, image=load_logo((40, 40)), text=""
        ).pack(side="left")
        self.brand_label = ctk.CTkLabel(
            brand,
            text="Complaint\nManager",
            text_color=COLORS["text"],
            font=FONT["logo"],
            justify="left",
        )
        self.brand_label.pack(side="left", padx=10)
        self.collapse_button = ctk.CTkButton(
            brand, text="<", width=26, height=26, corner_radius=8,
            fg_color="transparent", hover_color=COLORS["hover"],
            text_color=COLORS["subtext"], font=FONT["bold"],
            command=self.toggle_collapsed,
        )
        self.collapse_button.pack(side="right")

        # --- navigation ----------------------------------------------
        self.nav_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.nav_frame.pack(fill="x", padx=14)

        # --- spacer ---------------------------------------------------
        self.pack_propagate(False)

        # --- profile + logout (bottom) -------------------------------
        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(side="bottom", fill="x", padx=14, pady=14)

        self.profile = ctk.CTkFrame(
            bottom, fg_color=COLORS["card"], corner_radius=12
        )
        self.profile.pack(fill="x", pady=(0, 10))

        self.name_label = ctk.CTkLabel(
            self.profile, text="", text_color=COLORS["text"],
            font=FONT["bold"],
        )
        self.name_label.pack(anchor="w", padx=14, pady=(12, 0))

        self.email_label = ctk.CTkLabel(
            self.profile, text="", text_color=COLORS["subtext"],
            font=FONT["small"],
        )
        self.email_label.pack(anchor="w", padx=14, pady=(2, 0))

        self.role_badge = ctk.CTkLabel(
            self.profile,
            text="",
            corner_radius=999,
            padx=8,
            pady=2,
            font=FONT["small"],
        )
        self.role_badge.pack(anchor="w", padx=14, pady=(8, 12))

        self.logout_button = ghost_button(
            bottom,   "Log out" , command=self._confirm_logout,
            width=210, height=38,
            text_color=COLORS["error"],
            border_color=COLORS["danger_border"],
            hover_color=COLORS["danger_hover"],
        )
        self.logout_button.pack(fill="x")

    def _confirm_logout(self):
        """Ask before ending the session (confirmation dialog)."""
        if ask_confirm(
            self.app,
              "Log out?" ,
              "Are you sure you want to log out?",
            confirm_label="Log out",
            danger=True,
        ):
            self.app.logout()

    # --- collapse / expand -------------------------------------------
    def toggle_collapsed(self):
        self.set_collapsed(not self.collapsed)

    def set_collapsed(self, collapsed):
        self.collapsed = collapsed
        target = (self._collapsed_width if collapsed
                  else self._expanded_width)
        self._apply_collapsed_appearance()
        self._animate_width(target)

    def _animate_width(self, target):
        if self._anim_job is not None:
            try:
                self.after_cancel(self._anim_job)
            except Exception:
                pass
        start = int(self.winfo_width()) or self._expanded_width
        steps = 8

        def step(i):
            if i >= steps:
                self.configure(width=target)
                self._anim_job = None
                return
            width = int(start + (target - start) * (i + 1) / steps)
            self.configure(width=width)
            self._anim_job = self.after(16, lambda: step(i + 1))

        step(0)

    def _apply_collapsed_appearance(self):
        collapsed = self.collapsed
        self.collapse_button.configure(text=">" if collapsed else "<")
        if collapsed:
            self.brand_label.pack_forget()
            self.profile.pack_forget()
            self.logout_button.configure(text="Out")
            self.brand_frame.pack_forget()
            self.brand_frame.pack(fill="x", padx=10, pady=(22, 18),
                                  before=self.nav_frame)
        else:
            self.brand_frame.pack_forget()
            self.brand_frame.pack(fill="x", padx=20, pady=(22, 18),
                                  before=self.nav_frame)
            self.brand_label.pack(side="left", padx=10)
            self.profile.pack(fill="x", pady=(0, 10),
                              before=self.logout_button)
            self.logout_button.configure(text="Log out")
        for key, button in self.nav_buttons.items():
            label = self._nav_labels.get(key, key)
            short = label[0] if collapsed and label else label
            try:
                button.configure(text=short)
            except Exception:
                pass

    # ------------------------------------------------------------------

    def set_items(self, items):
        """Rebuild the navigation for the current role.

        items: list of (view_key, label)
        """
        for button in self.nav_buttons.values():
            button.destroy()
        self.nav_buttons.clear()
        self._nav_labels.clear()

        for key, label in items:
            self._nav_labels[key] = label
            shown = (label[0] if self.collapsed and label else label)
            button = ctk.CTkButton(
                self.nav_frame,
                text=shown,
                anchor="w",
                height=42,
                corner_radius=10,
                fg_color="transparent",
                hover_color=COLORS["hover"],
                text_color=COLORS["subtext"],
                font=FONT["body"],
                command=lambda k=key: self.app.show_view(k),
            )
            button.pack(fill="x", pady=3)
            self.nav_buttons[key] = button

    def set_active(self, key):
        for name, button in self.nav_buttons.items():
            if name == key:
                button.configure(
                    fg_color=COLORS["primary"],
                    text_color=COLORS["on_primary"],
                    hover_color=COLORS["primary_hover"],
                )
            else:
                button.configure(
                    fg_color="transparent",
                    text_color=COLORS["subtext"],
                    hover_color=COLORS["hover"],
                )

    def set_user(self, user):
        self.name_label.configure(text=user.get("name", ""))
        self.email_label.configure(text=user.get("email", ""))
        role = user.get("role", "")
        self.role_badge.configure(
            text=role,
            fg_color=ROLE_COLORS.get(role, COLORS["card"]),
            text_color=COLORS["on_primary"] if role else COLORS["text"],
        )
