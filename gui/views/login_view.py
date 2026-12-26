"""Unified login screen for all roles (CUSTOMER / AGENT / ADMIN)."""

import customtkinter as ctk

from components.buttons import primary_button
from components.sidebar import load_logo
from components.validation import is_valid_email, set_field_error
from theme import COLORS, FONT


class LoginView(ctk.CTkFrame):
    """Centered login card: logo, credentials, errors, register link."""

    def __init__(self, master, app):
        # Transparent so the auth-host glow backdrop shows through.
        super().__init__(master, fg_color="transparent",
                         corner_radius=0)
        self.app = app
        self.error_text = None

        # Center the card: flexible side columns, fixed-width middle
        # column; the card keeps pack propagation ON so it grows to fit
        # its content (CTkFrame's default height is only 200px!).
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0, minsize=430)
        self.grid_columnconfigure(2, weight=1)

        card = ctk.CTkFrame(
            self, fg_color=COLORS["card"],
            corner_radius=24, border_width=1, border_color=COLORS["border"],
        )
        card.grid(row=0, column=1, sticky="ew")

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=36, pady=34)

        # Logo + application name
        ctk.CTkLabel(inner, image=load_logo((64, 64)), text="").pack(
            anchor="n"
        )
        ctk.CTkLabel(
            inner, text=  "Complaint Manager" ,
            text_color=COLORS["text"], font=FONT["title"],
        ).pack(anchor="n", pady=(14, 0))
        ctk.CTkLabel(
            inner, text=  "Welcome back - please sign in to continue" ,
            text_color=COLORS["subtext"], font=FONT["body"],
        ).pack(anchor="n", pady=(4, 22))

        # Email
        ctk.CTkLabel(inner, text=  "Email" , text_color=COLORS["subtext"],
                     font=FONT["body"], anchor="w").pack(fill="x")
        self.email_entry = ctk.CTkEntry(
            inner, height=44, placeholder_text=  "you@example.com" ,
            fg_color=COLORS["input"], border_color=COLORS["border"],
            text_color=COLORS["text"], corner_radius=10,
        )
        self.email_entry.pack(fill="x", pady=(4, 2))
        self.email_error_label = ctk.CTkLabel(
            inner, text="", text_color=COLORS["error"],
            font=FONT["small"], anchor="w", justify="left",
        )
        self.email_error_label.pack(fill="x", pady=(0, 8))

        # Password with visibility toggle
        ctk.CTkLabel(inner, text=  "Password" , text_color=COLORS["subtext"],
                     font=FONT["body"], anchor="w").pack(fill="x")
        password_row = ctk.CTkFrame(inner, fg_color="transparent")
        password_row.pack(fill="x", pady=(4, 6))
        self.password_entry = ctk.CTkEntry(
            password_row, height=44, show="*",
            fg_color=COLORS["input"], border_color=COLORS["border"],
            text_color=COLORS["text"], corner_radius=10,
        )
        self.password_entry.pack(side="left", fill="x", expand=True)
        self.toggle_button = ctk.CTkButton(
            password_row, text=  "Show" , width=64, height=44,
            fg_color=COLORS["input"], hover_color=COLORS["hover"],
            border_width=1, border_color=COLORS["border"],
            text_color=COLORS["subtext"], corner_radius=10,
            command=self._toggle_password,
        )
        self.toggle_button.pack(side="right", padx=(8, 0))
        self.password_error_label = ctk.CTkLabel(
            inner, text="", text_color=COLORS["error"],
            font=FONT["small"], anchor="w", justify="left",
        )
        self.password_error_label.pack(fill="x", pady=(0, 2))
        self._is_loading = False
        self.email_entry.bind(
            "<KeyRelease>",
            lambda _e: set_field_error(
                self.email_error_label, self.email_entry, ""))
        self.password_entry.bind(
            "<KeyRelease>",
            lambda _e: set_field_error(
                self.password_error_label, self.password_entry, ""))

        # Error message
        self.error_label = ctk.CTkLabel(
            inner, text="", text_color=COLORS["error"],
            font=FONT["body"], wraplength=340, justify="left",
        )
        self.error_label.pack(fill="x", pady=(4, 8))

        # Login button (loading state)
        self.login_button = primary_button(
            inner,   "Sign in" , command=self.on_login, width=358, height=46
        )
        self.login_button.pack(fill="x", pady=(6, 16))

        self.progress = ctk.CTkProgressBar(
            inner, mode="indeterminate", height=6,
            progress_color=COLORS["primary"],
        )

        # Create-account link
        link_row = ctk.CTkFrame(inner, fg_color="transparent")
        link_row.pack(fill="x")
        ctk.CTkLabel(
            link_row, text=  "No account yet?" ,
            text_color=COLORS["subtext"], font=FONT["body"],
        ).pack(side="left")
        ctk.CTkButton(
            link_row, text=  "Create Account" , command=self._go_register,
            fg_color="transparent", hover_color=COLORS["hover"],
            text_color=COLORS["secondary"], font=FONT["bold"],
            width=130, height=28, corner_radius=8,
        ).pack(side="right")

        # Enter key submits
        self.bind("<Return>", lambda _e: self.on_login())
        self.email_entry.focus_set()

    # ------------------------------------------------------------------

    def on_show(self):
        """Reset state each time the screen appears."""
        self.set_error("")
        set_field_error(self.email_error_label, self.email_entry, "")
        set_field_error(self.password_error_label, self.password_entry, "")
        self._set_loading(False)
        self.password_entry.delete(0, "end")
        self.email_entry.focus_set()

    def focus_first(self):
        """Initial keyboard focus for this screen."""
        try:
            self.email_entry.focus_set()
        except Exception:
            pass

    def _toggle_password(self):
        self._password_visible = not getattr(self, "_password_visible", False)
        mask = "" if self._password_visible else "*"
        # Set the underlying Tk entry directly
        self.password_entry._entry.configure(show=mask)
        self.toggle_button.configure(
            text="Hide" if self._password_visible else "Show")
        self.password_entry.focus_set()
        
    def set_error(self, message):
        self.error_label.configure(text=message or "")

    def _set_loading(self, loading):
        self._is_loading = loading
        if loading:
            try:
                self.progress.pack(fill="x", pady=(0, 12))
                self.progress.start(70)
            except Exception:
                pass
            self.login_button.configure(state="disabled",
                                        text=  "Signing in..." )
        else:
            try:
                self.progress.stop()
                self.progress.pack_forget()
            except Exception:
                pass
            self.login_button.configure(state="normal", text=  "Sign in" )

    def _go_register(self):
        self.app.show_view("register")

    def on_login(self):
        if getattr(self, "_is_loading", False):
            return  # ignore Enter/clicks while a sign-in is in flight
        email = self.email_entry.get().strip()
        password = self.password_entry.get()

        # Client-side validation next to the fields; the backend stays
        # the authority for credential checks.
        set_field_error(self.email_error_label, self.email_entry, "")
        set_field_error(self.password_error_label, self.password_entry, "")
        first_invalid = None
        if not email:
            set_field_error(self.email_error_label, self.email_entry,
                            "Email is required.")
            first_invalid = self.email_entry
        elif not is_valid_email(email):
            set_field_error(self.email_error_label, self.email_entry,
                            "Please enter a valid email address.")
            first_invalid = self.email_entry
        if not password:
            set_field_error(self.password_error_label,
                            self.password_entry, "Password is required.")
            if first_invalid is None:
                first_invalid = self.password_entry
        if first_invalid is not None:
            self.set_error("Please fix the highlighted fields.")
            first_invalid.focus_set()
            return

        self.set_error("")
        self._set_loading(True)

        # Network call runs off the UI thread; the UI is updated on the
        # main thread when it finishes.
        def work():
            return self.app.session.login(email, password)

        def on_success(_data):
            self._set_loading(False)
            self.app.on_login_success()

        def on_error(error):
            self._set_loading(False)
            if getattr(error, "status", None) is None:
                # Network failure: friendly connection guidance.
                self.set_error(self.app.friendly_message(error))
            else:
                # Backend message (e.g. invalid credentials) verbatim.
                self.set_error(getattr(error, "message", str(error)))

        self.app.run_in_background(work, on_success, on_error)
