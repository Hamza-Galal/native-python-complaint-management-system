"""Admin user management: customers and agents (existing APIs only)."""

from tkinter import ttk

import customtkinter as ctk

from components.buttons import ghost_button, primary_button
from components.dialogs import ask_confirm
from components.validation import is_valid_email, password_problem, \
    set_field_error
from components.tables import setup_style
from theme import COLORS, FONT
from utils import fit_dialog, format_date


class UsersView(ctk.CTkFrame):
    """Two tabs: Customers (list/status) and Agents (create/status)."""

    def __init__(self, master, app):
        super().__init__(master, fg_color=COLORS["bg"], corner_radius=0)
        self.app = app
        self._loading = False
        self._action_busy = False
        self._action_buttons = []

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(20, 8))
        ctk.CTkLabel(header, text=  "User Management" ,
                     text_color=COLORS["text"],
                     font=FONT["h1"]).pack(side="left")
        refresh_button = ghost_button(
            header,   "Refresh" , command=self.load,
            width=110, height=38)
        refresh_button.pack(side="right")
        self._action_buttons.append(refresh_button)

        setup_style()
        self.notebook = ttk.Notebook(self, style="Dark.Notebook")
        self.notebook.pack(fill="both", expand=True, padx=24,
                           pady=(0, 20))

        # --- customers tab --------------------------------------------
        customers_tab = ctk.CTkFrame(self.notebook,
                                     fg_color=COLORS["card"])
        self.notebook.add(customers_tab, text=  "  Customers  " )
        self.customers_tree = self._build_table(
            customers_tab,
            columns=[
                ("name",   "Name" , 170),
                ("email",   "Email" , 220),
                ("phone",   "Phone" , 130),
                ("address",   "Address" , 170),
                ("active",   "Active" , 80),
            ],
        )
        customer_buttons = ctk.CTkFrame(customers_tab,
                                        fg_color="transparent")
        customer_buttons.pack(fill="x", padx=14, pady=(0, 14))
        btn = ghost_button(
            customer_buttons,   "Activate" ,
            command=lambda: self._set_customer_active(True),
            width=120, height=36)
        btn.pack(side="left", padx=(0, 8))
        self._action_buttons.append(btn)
        btn = ghost_button(
            customer_buttons,   "Deactivate" ,
            command=lambda: self._set_customer_active(False),
            width=120, height=36)
        btn.pack(side="left")
        self._action_buttons.append(btn)
        self.customers_empty = ctk.CTkLabel(
            customers_tab, text="",
            text_color=COLORS["subtext"], font=FONT["body"])
        self.customers_empty.place(relx=0.5, rely=0.45, anchor="center")

        # --- agents tab ------------------------------------------------
        agents_tab = ctk.CTkFrame(self.notebook, fg_color=COLORS["card"])
        self.notebook.add(agents_tab, text=  "  Agents  " )
        self.agents_tree = self._build_table(
            agents_tab,
            columns=[
                ("name",   "Name" , 180),
                ("email",   "Email" , 230),
                ("active",   "Active" , 80),
                ("created",   "Created" , 150),
            ],
        )
        agent_buttons = ctk.CTkFrame(agents_tab, fg_color="transparent")
        agent_buttons.pack(fill="x", padx=14, pady=(0, 14))
        btn = primary_button(agent_buttons,   "+  New Agent..." ,
                             command=self._on_new_agent,
                             width=160, height=36)
        btn.pack(side="left")
        self._action_buttons.append(btn)
        btn = ghost_button(agent_buttons,   "Activate" ,
                           command=lambda: self._set_agent_active(True),
                           width=120, height=36)
        btn.pack(side="left", padx=(10, 8))
        self._action_buttons.append(btn)
        btn = ghost_button(agent_buttons,   "Deactivate" ,
                           command=lambda: self._set_agent_active(False),
                           width=120, height=36)
        btn.pack(side="left")
        self._action_buttons.append(btn)
        self.agents_empty = ctk.CTkLabel(
            agents_tab, text="",
            text_color=COLORS["subtext"], font=FONT["body"])
        self.agents_empty.place(relx=0.5, rely=0.45, anchor="center")

    # ------------------------------------------------------------------

    @staticmethod
    def _build_table(parent, columns):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=14, pady=14)
        from components.tables import make_treeview
        # Small requested height keeps the tab action buttons visible
        # at the minimum window size; the tree stretches on larger ones.
        tree, _sb = make_treeview(frame, columns, height=9)
        return tree

    def on_show(self):
        self.load()

    def refresh(self):
        self.load()

    def focus_first(self):
        try:
            self.customers_tree.focus_set()
        except Exception:
            pass

    def _set_buttons_enabled(self, enabled):
        state = "normal" if enabled else "disabled"
        for button in self._action_buttons:
            try:
                button.configure(state=state)
            except Exception:
                pass

    def load(self):
        if self._loading:
            return
        self._loading = True
        self._set_buttons_enabled(False)

        def work():
            customers = self.app.client.get("/api/customers")
            agents = self.app.client.get("/api/agents")
            return customers, agents

        def on_success(result):
            self._loading = False
            if not self._action_busy:
                self._set_buttons_enabled(True)
            customers, agents = result

            prev_customer = self.customers_tree.selection()
            prev_agent = self.agents_tree.selection()
            self.customers_tree.delete(
                *self.customers_tree.get_children())
            for customer in customers or []:
                self.customers_tree.insert(
                    "", "end", iid=customer["id"],
                    tags=("RESOLVED" if customer.get("active")
                          else "REJECTED",),
                    values=(
                        customer.get("name", ""),
                        customer.get("email", ""),
                        customer.get("phone") or "—",
                        customer.get("address") or "—",
                        "Yes" if customer.get("active") else "No",
                    ),
                )

            self._restore_selection(self.customers_tree, prev_customer)
            self.customers_empty.configure(
                text=("" if customers else
                      "No customers yet. Customers appear here after "
                      "they register."))

            self.agents_tree.delete(*self.agents_tree.get_children())
            for agent in agents or []:
                self.agents_tree.insert(
                    "", "end", iid=agent["id"],
                    tags=("RESOLVED" if agent.get("active")
                          else "REJECTED",),
                    values=(
                        agent.get("name", ""),
                        agent.get("email", ""),
                        "Yes" if agent.get("active") else "No",
                        format_date(agent.get("createdAt")),
                    ),
                )

            self._restore_selection(self.agents_tree, prev_agent)
            self.agents_empty.configure(
                text=("" if agents else
                      "No agents yet. Use \u201cNew Agent\u201d to "
                      "create the first agent account."))

        def on_error(error):
            self._loading = False
            if not self._action_busy:
                self._set_buttons_enabled(True)
            self.app.show_toast(
                "error", self.app.friendly_message(error),
                retry_label="Retry", action_cmd=self.load)

        self.app.run_in_background(work, on_success, on_error)

    @staticmethod
    def _restore_selection(tree, previous):
        if not previous:
            return
        item_id = previous[0]
        if item_id in tree.get_children():
            try:
                tree.selection_set(item_id)
                tree.focus(item_id)
                tree.see(item_id)
            except Exception:
                pass

    # ------------------------------------------------------------------

    def _selected(self, tree, label):
        selection = tree.selection()
        if not selection:
            self.app.show_warning(
                f"Please select a {label} first.")
            return None
        return selection[0]

    def _selected_name(self, tree):
        selection = tree.selection()
        if not selection:
            return ""
        try:
            values = tree.item(selection[0], "values")
            return str(values[0]) if values else ""
        except Exception:
            return ""

    def _set_customer_active(self, active):
        customer_id = self._selected(self.customers_tree, "customer")
        if customer_id is None:
            return
        if not active:
            name = self._selected_name(self.customers_tree) or "this customer"
            if not ask_confirm(
                self.app,
                  "Deactivate customer?" ,
                f'Deactivate {name}? They will no longer be able to '
                "sign in until reactivated.",
                confirm_label="Deactivate",
                danger=True,
            ):
                return
        self._run(
            lambda: self.app.client.patch(
                f"/api/customers/{customer_id}/status",
                {"active": active}),
            "Customer activated." if active else "Customer deactivated.",
        )

    def _set_agent_active(self, active):
        agent_id = self._selected(self.agents_tree, "agent")
        if agent_id is None:
            return
        if not active:
            name = self._selected_name(self.agents_tree) or "this agent"
            if not ask_confirm(
                self.app,
                  "Deactivate agent?" ,
                f'Deactivate {name}? They will no longer be able to '
                "sign in until reactivated.",
                confirm_label="Deactivate",
                danger=True,
            ):
                return
        self._run(
            lambda: self.app.client.patch(
                f"/api/agents/{agent_id}/status",
                {"active": active}),
            "Agent activated." if active else "Agent deactivated.",
        )

    def _run(self, work, success_message=None):
        if self._action_busy:
            return
        self._action_busy = True
        self._set_buttons_enabled(False)

        def on_success(_result):
            self._action_busy = False
            if success_message:
                self.app.show_success(success_message)
            self.load()

        def on_error(error):
            self._action_busy = False
            self._set_buttons_enabled(True)
            self.app.show_error(error)

        self.app.run_in_background(work, on_success, on_error)

    # ------------------------------------------------------------------

    def _on_new_agent(self):
        if self._action_busy:
            return
        prev_focus = None
        try:
            prev_focus = self.app.focus_get()
        except Exception:
            pass
        dialog = ctk.CTkToplevel(self.app)
        dialog.title(  "New Agent" )
        dialog.configure(fg_color=COLORS["bg"])
        dialog.grab_set()
        dialog.transient(self.app)
        dialog.resizable(False, False)

        inner = ctk.CTkFrame(dialog, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=26, pady=24)
        ctk.CTkLabel(inner, text=  "Create an agent account" ,
                     text_color=COLORS["text"], font=FONT["h1"]).pack(
            anchor="w")
        ctk.CTkLabel(
            inner,
            text=  "Agents can be assigned to complaints by an administrator." ,
            text_color=COLORS["subtext"], font=FONT["body"],
        ).pack(anchor="w", pady=(2, 16))

        entries = {}
        field_errors = {}
        for key, label, placeholder in (
            ("name",   "Name" ,   "Agent name" ),
            ("email",   "Email" ,   "agent@example.com" ),
            ("password",   "Password" ,   "At least 8 characters" ),
        ):
            ctk.CTkLabel(inner, text=label, text_color=COLORS["subtext"],
                         font=FONT["body"], anchor="w").pack(fill="x")
            entry = ctk.CTkEntry(
                inner, height=42, placeholder_text=placeholder,
                fg_color=COLORS["input"],
                border_color=COLORS["border"],
                text_color=COLORS["text"], corner_radius=10,
                show="*" if key == "password" else "",
            )
            entry.pack(fill="x", pady=(3, 1))
            error_label = ctk.CTkLabel(
                inner, text="", text_color=COLORS["error"],
                font=FONT["small"], anchor="w", justify="left")
            error_label.pack(fill="x", pady=(0, 6))
            entry.bind(
                "<KeyRelease>",
                lambda _e, lbl=error_label, ent=entry:
                    set_field_error(lbl, ent, ""))
            entries[key] = entry
            field_errors[key] = error_label

        message_label = ctk.CTkLabel(inner, text="",
                                     text_color=COLORS["error"],
                                     font=FONT["body"], anchor="w")
        message_label.pack(fill="x")

        submitting = {"active": False}

        def close_dialog():
            try:
                dialog.destroy()
            except Exception:
                pass
            if prev_focus is not None:
                try:
                    if prev_focus.winfo_exists() \
                            and prev_focus.winfo_ismapped():
                        prev_focus.focus_set()
                except Exception:
                    pass

        def submit():
            if submitting["active"]:
                return
            name = entries["name"].get().strip()
            email = entries["email"].get().strip()
            password = entries["password"].get()
            errors = {}
            if not name:
                errors["name"] = "Name is required."
            if not email:
                errors["email"] = "Email is required."
            elif not is_valid_email(email):
                errors["email"] = "Please enter a valid email address."
            problem = password_problem(password)
            if problem:
                errors["password"] = problem
            first_invalid = None
            for key in ("name", "email", "password"):
                message = errors.get(key, "")
                set_field_error(field_errors[key], entries[key], message)
                if message and first_invalid is None:
                    first_invalid = entries[key]
            if errors:
                message_label.configure(
                    text=next(iter(errors.values())))
                first_invalid.focus_set()
                return
            message_label.configure(text="")
            submitting["active"] = True
            submit_button.configure(state="disabled",
                                    text=  "Creating..." )

            def work():
                return self.app.client.post(
                    "/api/agents",
                    {"name": name, "email": email,
                     "password": password},
                )

            def on_success(_agent):
                close_dialog()
                self.app.show_success(  "Agent created successfully." )
                self.load()

            def on_error(error):
                submitting["active"] = False
                submit_button.configure(state="normal",
                                        text=  "Create Agent" )
                if getattr(error, "status", None) is None:
                    message = self.app.friendly_message(error)
                else:
                    message = getattr(error, "message", str(error))
                message_label.configure(text=message)

            self.app.run_in_background(work, on_success, on_error)

        buttons = ctk.CTkFrame(inner, fg_color="transparent")
        buttons.pack(fill="x", pady=(14, 0))
        submit_button = primary_button(buttons,   "Create Agent" ,
                                       command=submit,
                                       width=170, height=42)
        submit_button.pack(side="left")
        ghost_button(buttons,   "Cancel" , command=close_dialog,
                     width=110, height=42).pack(side="right")
        dialog.protocol("WM_DELETE_WINDOW", close_dialog)
        dialog.bind("<Escape>", lambda _e: close_dialog())
        for entry in entries.values():
            entry.bind("<Return>", lambda _e: submit())

        # Size the window to its content so the buttons are never
        # clipped, and center it over the main window.
        fit_dialog(dialog, self.app, 470)
        dialog.after(80, lambda: (
            dialog.lift(), dialog.focus_force(),
            entries["name"].focus_set(),
        ))
