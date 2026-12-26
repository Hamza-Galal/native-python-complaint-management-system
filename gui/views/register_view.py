"""Create Account screen - public registration is CUSTOMER only.

Connected to the backend's existing POST /api/auth/register endpoint.
The backend always assigns the CUSTOMER role itself; no role value is
ever sent from the GUI.
"""

import re

import customtkinter as ctk

from components.buttons import primary_button
from components.sidebar import load_logo
from components.validation import is_valid_email, password_problem, \
    set_field_error
from theme import COLORS, FONT

EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class RegisterView(ctk.CTkFrame):
    """Registration card: name, email, password, confirmation."""

    def __init__(self, master, app):
        # Transparent so the auth-host glow backdrop shows through.
        super().__init__(master, fg_color="transparent",
                         corner_radius=0)
        self.app = app

        # Fixed-width middle column with flexible side columns; the card
        # keeps pack propagation ON so it grows to fit all form fields
        # (CTkFrame's default height is only 200px).
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0, minsize=450)
        self.grid_columnconfigure(2, weight=1)

        card = ctk.CTkFrame(
            self, fg_color=COLORS["card"],
            corner_radius=24, border_width=1, border_color=COLORS["border"],
        )
        card.grid(row=0, column=1, sticky="ew")

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=36, pady=8)

        # Header
        ctk.CTkLabel(inner, image=load_logo((40, 40)), text="").pack(
            anchor="n"
        )
        ctk.CTkLabel(
            inner, text=  "Create Account" ,
            text_color=COLORS["text"], font=FONT["title"],
        ).pack(anchor="n", pady=(2, 0))
        ctk.CTkLabel(
            inner,
            text=  "Register a customer account to submit and track your complaints." ,
            text_color=COLORS["subtext"], font=FONT["body"],
            wraplength=360, justify="center",
        ).pack(anchor="n", pady=(1, 2))

        # Fields
        self.fields = {}
        self.field_errors = {}
        self._is_loading = False
        for key, label, placeholder in (
            ("name",   "Full name" ,   "John Doe" ),
            ("email",   "Email" ,   "you@example.com" ),
            ("password",   "Password" ,   "At least 8 characters" ),
            ("confirm",   "Confirm password" ,   "Repeat your password" ),
        ):
            ctk.CTkLabel(
                inner, text=label, text_color=COLORS["subtext"],
                font=FONT["body"], anchor="w",
            ).pack(fill="x")
            entry = ctk.CTkEntry(
                inner, height=36, placeholder_text=placeholder,
                fg_color=COLORS["input"], border_color=COLORS["border"],
                text_color=COLORS["text"], corner_radius=10,
                show="*" if key in ("password", "confirm") else "",
            )
            entry.pack(fill="x", pady=(1, 0))
            error_label = ctk.CTkLabel(
                inner, text="", text_color=COLORS["error"],
                font=FONT["small"], anchor="w", justify="left",
            )
            error_label.pack(fill="x", pady=(0, 1))
            entry.bind(
                "<KeyRelease>",
                lambda _e, lbl=error_label, ent=entry:
                    set_field_error(lbl, ent, ""))
            self.fields[key] = entry
            self.field_errors[key] = error_label

        # Messages
        self.message_label = ctk.CTkLabel(
            inner, text="", font=FONT["body"], wraplength=370,
            justify="left",
        )
        self.message_label.pack(fill="x", pady=(0, 4))

        # Submit
        self.submit_button = primary_button(
            inner,   "Create Account" , command=self.on_submit,
            width=378, height=44,
        )
        self.submit_button.pack(fill="x", pady=(0, 4))

        self.progress = ctk.CTkProgressBar(
            inner, mode="indeterminate", height=6,
            progress_color=COLORS["primary"],
        )

        # Back to login
        back_row = ctk.CTkFrame(inner, fg_color="transparent")
        back_row.pack(fill="x")
        ctk.CTkLabel(
            back_row, text=  "Already have an account?" ,
            text_color=COLORS["subtext"], font=FONT["body"],
        ).pack(side="left")
        ctk.CTkButton(
            back_row, text=  "Back to Login" , command=self._go_login,
            fg_color="transparent", hover_color=COLORS["hover"],
            text_color=COLORS["secondary"], font=FONT["bold"],
            width=120, height=28, corner_radius=8,
        ).pack(side="right")

        self.bind("<Return>", lambda _e: self.on_submit())

    # ------------------------------------------------------------------

    def on_show(self):
        self._set_message("")
        self._set_loading(False)
        for key, entry in self.fields.items():
            entry.delete(0, "end")
            set_field_error(self.field_errors[key], entry, "")
        self.fields["name"].focus_set()

    def focus_first(self):
        """Initial keyboard focus for this screen."""
        try:
            self.fields["name"].focus_set()
        except Exception:
            pass

    def _set_message(self, text, error=True):
        self.message_label.configure(
            text=text or "",
            text_color=COLORS["error"] if error else COLORS["success"],
        )

    def _set_loading(self, loading):
        self._is_loading = loading
        if loading:
            try:
                self.progress.pack(fill="x", pady=(0, 10))
                self.progress.start(70)
            except Exception:
                pass
            self.submit_button.configure(state="disabled",
                                         text=  "Creating account..." )
        else:
            try:
                self.progress.stop()
                self.progress.pack_forget()
            except Exception:
                pass
            self.submit_button.configure(state="normal",
                                         text=  "Create Account" )

    def _go_login(self):
        self.app.show_view("login")

    def _validate(self):
        """Return (values, errors) with per-field messages.

        Mirrors the backend's published rules (email shape, password
        length 8-128); the backend remains the final authority.
        """
        name = self.fields["name"].get().strip()
        email = self.fields["email"].get().strip()
        password = self.fields["password"].get()
        confirm = self.fields["confirm"].get()

        errors = {}
        if not name:
            errors["name"] = "Full name is required."
        if not email:
            errors["email"] = "Email is required."
        elif not is_valid_email(email):
            errors["email"] = "Please enter a valid email address."
        problem = password_problem(password)
        if problem:
            errors["password"] = problem
        if not confirm:
            errors["confirm"] = "Please confirm your password."
        elif confirm != password:
            errors["confirm"] = "Passwords do not match."
        if errors:
            return None, errors
        return (name, email, password), {}

    def on_submit(self):
        if getattr(self, "_is_loading", False):
            return  # ignore Enter/clicks while registering
        values, errors = self._validate()
        first_invalid = None
        for key in ("name", "email", "password", "confirm"):
            message = errors.get(key, "")
            set_field_error(self.field_errors[key], self.fields[key],
                            message)
            if message and first_invalid is None:
                first_invalid = self.fields[key]
        if errors:
            first_message = next(iter(errors.values()))
            self._set_message(first_message, error=True)
            if first_invalid is not None:
                first_invalid.focus_set()
            return

        name, email, password = values
        self._set_message("")
        self._set_loading(True)

        # The backend assigns the CUSTOMER role itself - no role is sent.
        def work():
            return self.app.session.register(name, email, password)

        def on_success(_response):
            self._set_loading(False)
            self._set_message(
                  "Account created successfully! Redirecting to login..." ,
                error=False,
            )
            self.after(1400, self._go_login)

        def on_error(error_obj):
            self._set_loading(False)
            if getattr(error_obj, "status", None) is None:
                message = self.app.friendly_message(error_obj)
            else:
                # Backend validation errors (e.g. duplicate email)
                # stay verbatim; entered data is preserved.
                message = getattr(error_obj, "message", str(error_obj))
            self._set_message(message, error=True)

        self.app.run_in_background(work, on_success, on_error)
