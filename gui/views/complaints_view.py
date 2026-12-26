"""Complaints management: table, search, status filter, sorting, pagination."""

import customtkinter as ctk

from components.buttons import ghost_button, primary_button
from components.tables import insert_complaint_row, make_treeview
from components.validation import set_field_error
from theme import COLORS, FONT, STATUS_COLORS
from utils import fit_dialog

STATUS_FILTERS = [  "All" ] + list(STATUS_COLORS.keys())
PAGE_SIZE = 20


class ComplaintsView(ctk.CTkFrame):
    """Role-aware complaints table (visibility is applied by the
    backend based on the authenticated user)."""

    def __init__(self, master, app):
        super().__init__(master, fg_color=COLORS["bg"], corner_radius=0)
        self.app = app
        self.page = 0
        self.total_pages = 0
        self.category_names = {}
        self.agent_names = {}
        self._loading = False
        self._pending_reload = False
        self._submit_dialog_open = False

        # --- toolbar --------------------------------------------------
        # Two rows so every control stays reachable at narrow window
        # widths: row 1 = search (expanding) + status + sort filters,
        # row 2 = actions. A single row overflowed at widths < 1280.
        toolbar = ctk.CTkFrame(self, fg_color="transparent")
        toolbar.pack(fill="x", padx=24, pady=(20, 8))
        row1 = ctk.CTkFrame(toolbar, fg_color="transparent", height=40)
        row1.pack(fill="x")
        row2 = ctk.CTkFrame(toolbar, fg_color="transparent", height=40)
        row2.pack(fill="x", pady=(8, 0))

        self.search_entry = ctk.CTkEntry(
            row1, width=200, height=40,
            placeholder_text=  "Search title or description..." ,
            fg_color=COLORS["input"], border_color=COLORS["border"],
            text_color=COLORS["text"], corner_radius=10,
        )
        self.search_entry.pack(side="left", expand=True, fill="x")
        self.search_entry.bind("<Return>", lambda _e: self.on_search())
        self.search_entry.bind("<KeyRelease>", self._schedule_search)
        self._debounce_id = None

        self.status_menu = ctk.CTkOptionMenu(
            row1, values=STATUS_FILTERS, width=170, height=40,
            fg_color=COLORS["input"], button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            dropdown_fg_color=COLORS["card"],
            dropdown_hover_color=COLORS["hover"],
            text_color=COLORS["text"],
            command=lambda _v: self.on_search(),
        )
        self.status_menu.set(  "All" )
        self.status_menu.pack(side="left", padx=(10, 0))

        self.sort_menu = ctk.CTkOptionMenu(
            row1,
            values=[label for label, _by, _dir in self._sort_options()],
            width=180, height=40,
            fg_color=COLORS["input"], button_color=COLORS["primary"],
            button_hover_color=COLORS["primary_hover"],
            dropdown_fg_color=COLORS["card"],
            dropdown_hover_color=COLORS["hover"],
            text_color=COLORS["text"],
            command=lambda _v: self.on_search(),
        )
        self.sort_menu.set(self._sort_options()[0][0])
        self.sort_menu.pack(side="left", padx=(10, 0))

        self.search_button = ghost_button(
            row2,   "Search" , command=self.on_search,
            width=100, height=40)
        self.search_button.pack(side="left", padx=(10, 0))
        self.clear_button = ghost_button(
            row2,   "Clear" , command=self.on_clear,
            width=90, height=40)
        self.clear_button.pack(side="left", padx=(6, 0))

        self.new_button = primary_button(
            row2,   "+  Submit Complaint" , command=self.on_new_complaint,
            width=210, height=40,
        )
        self.new_button.pack(side="right")

        # --- table ----------------------------------------------------
        table_card = ctk.CTkFrame(
            self, fg_color=COLORS["card"], corner_radius=16,
            border_width=1, border_color=COLORS["border"],
        )
        table_card.pack(fill="both", expand=True, padx=24, pady=(4, 8))

        tree_frame = ctk.CTkFrame(table_card, fg_color="transparent")
        tree_frame.pack(fill="both", expand=True, padx=16, pady=(14, 8))

        columns = [
            ("id",   "Complaint ID" , 250),
            ("title",   "Title" , 210),
            ("category",   "Category" , 130),
            ("status",   "Status" , 160),
            ("priority",   "Priority" , 95),
            ("created",   "Created" , 110),
            ("assigned",   "Assigned Agent" , 130),
        ]
        # Requested height stays small so the footer (Open Details /
        # pagination) remains visible at the 900x620 minimum window
        # size; the grid still stretches the tree on larger windows.
        self.tree, _sb = make_treeview(tree_frame, columns, height=8)
        self.tree.bind("<Double-1>", lambda _e: self.on_open())
        # Keyboard: Enter/Space open the selected row; arrow keys are
        # handled natively by the treeview once it has focus.
        self.tree.bind("<Return>", lambda _e: self.on_open())
        self.tree.bind("<space>", lambda _e: self.on_open())

        self.empty_label = ctk.CTkLabel(
            table_card,
            text=  "No complaints match the current filter." ,
            text_color=COLORS["subtext"], font=FONT["body"],
        )
        self.empty_label.pack(pady=(0, 10))

        # --- footer / pagination --------------------------------------
        footer = ctk.CTkFrame(self, fg_color="transparent", height=44)
        footer.pack(fill="x", padx=24, pady=(0, 16))

        self.open_button = primary_button(
            footer,   "Open Details" , command=self.on_open,
            width=150, height=38)
        self.open_button.pack(side="left")
        self.page_label = ctk.CTkLabel(
            footer, text="", text_color=COLORS["subtext"],
            font=FONT["body"],
        )
        self.page_label.pack(side="left", expand=True)

        self.next_button = ghost_button(footer,   "Next  →" ,
                                        command=self.on_next,
                                        width=100, height=38)
        self.next_button.pack(side="right")
        self.prev_button = ghost_button(footer,   "←  Previous" ,
                                        command=self.on_previous,
                                        width=110, height=38)
        self.prev_button.pack(side="right", padx=(0, 8))

    # ------------------------------------------------------------------

    def on_show(self, action=None, **_kwargs):
        self.set_role_visibility()
        self.load()
        if action == "new" and self.app.session.is_customer:
            # Opened from the dashboard quick action.
            self.after(300, self.on_new_complaint)

    def refresh(self):
        self.load()

    def focus_first(self):
        """Initial focus + Ctrl+F target: the search box."""
        try:
            self.search_entry.focus_set()
        except Exception:
            pass

    def focus_search(self):
        self.focus_first()

    def open_submit_dialog(self):
        """Public entry for Ctrl+N; the dialog itself self-guards."""
        self.on_new_complaint()

    def set_role_visibility(self):
        # Only customers may create complaints (backend enforces it too).
        if self.app.session.is_customer:
            self.new_button.pack(side="right")
        else:
            self.new_button.pack_forget()

    # ------------------------------------------------------------------

    def _sort_options(self):
        """(display label, backend sortBy, sortDirection) triples.

        Labels are translated at call time so they stay correct
        after a language switch rebuilds this view. Only fields the
        backend accepts (ComplaintSearchValidator.VALID_SORT_FIELDS)
        are offered, and priority ordering was verified against the
        live API (DESC = URGENT/HIGH before LOW).
        """
        return [
            (  "Newest first" , "createdAt", "DESC"),
            (  "Oldest first" , "createdAt", "ASC"),
            (  "Recently updated" , "updatedAt", "DESC"),
            (  "Priority: highest first" , "priority", "DESC"),
            (  "Title A–Z" , "title", "ASC"),
        ]

    def _set_busy(self, busy):
        state = "disabled" if busy else "normal"
        for button in (getattr(self, "search_button", None),
                       getattr(self, "clear_button", None),
                       getattr(self, "open_button", None),
                       getattr(self, "new_button", None)):
            if button is not None:
                try:
                    button.configure(state=state)
                except Exception:
                    pass

    def load(self):
        if self._loading:
            # Remember the intent: run once more when this load ends
            # (e.g. the user kept typing/searching meanwhile).
            self._pending_reload = True
            return
        self._loading = True
        self._set_busy(True)

        params = {"page": str(self.page), "size": str(PAGE_SIZE)}
        search = self.search_entry.get().strip()
        if search:
            params["search"] = search
        status = self.status_menu.get()
        if status and status !=   "All" :
            params["status"] = status
        sort_map = {label: (by, direction)
                    for label, by, direction in self._sort_options()}
        sort_by, sort_direction = sort_map.get(
            self.sort_menu.get(), ("createdAt", "DESC"))
        params["sortBy"] = sort_by
        params["sortDirection"] = sort_direction

        is_admin = self.app.session.is_admin

        def work():
            complaints = self.app.client.get("/api/complaints",
                                             params=params)
            categories = self.app.client.get("/api/categories")
            agents = []
            if is_admin:
                agents = self.app.client.get("/api/agents")
            return complaints, categories, agents

        def on_success(result):
            self._loading = False
            self._set_busy(False)
            complaints, categories, agents = result
            self.category_names = {
                c["id"]: c["name"] for c in categories or []
            }
            self.agent_names = {
                a["id"]: a["name"] for a in agents or []
            }

            content = complaints.get("content", [])
            self.total_pages = complaints.get("totalPages", 0)
            total = complaints.get("totalElements", 0)

            previous_selection = self.tree.selection()
            previous_id = previous_selection[0] if previous_selection \
                else None
            self.tree.delete(*self.tree.get_children())
            for complaint in content:
                insert_complaint_row(
                    self.tree, complaint,
                    self.category_names, self.agent_names,
                )
            # Keep the keyboard user's place across refreshes.
            if previous_id and previous_id in self.tree.get_children():
                try:
                    self.tree.selection_set(previous_id)
                    self.tree.focus(previous_id)
                    self.tree.see(previous_id)
                except Exception:
                    pass

            if content:
                empty_text = ""
            elif search or (status and status !=   "All" ):
                empty_text = (
                    "No complaints match your search. Try different "
                    "keywords, or press Clear to reset the filters.")
            elif self.app.session.is_customer:
                empty_text = (
                    "You have not submitted any complaints yet. "
                    "Use “Submit Complaint” to create your "
                    "first one.")
            elif self.app.session.is_agent:
                empty_text = (
                    "No complaints are assigned to you yet. "
                    "Assigned complaints will appear here.")
            else:
                empty_text = (
                    "There are no complaints in the system yet.")
            self.empty_label.configure(text=empty_text)
            self.page_label.configure(
                text=  "Page {page} of {pages}  ({n} complaint(s))" .format(
                    page=self.page + 1,
                    pages=max(self.total_pages, 1), n=total)
            )
            self.prev_button.configure(
                state="normal" if self.page > 0 else "disabled")
            self.next_button.configure(
                state=("normal" if self.total_pages
                       and self.page < self.total_pages - 1
                       else "disabled"))

        def on_error(error):
            self._loading = False
            self._set_busy(False)
            self.app.show_toast(
                "error", self.app.friendly_message(error),
                retry_label="Retry", action_cmd=self.load)
            self._finish_pending()

        def on_success_with_pending(result):
            on_success(result)
            self._finish_pending()

        self.app.run_in_background(work, on_success_with_pending,
                                   on_error)

    def _finish_pending(self):
        if self._pending_reload and not self._loading:
            self._pending_reload = False
            self.load()

    # ------------------------------------------------------------------

    _SKIP_KEYS = {"Shift_L", "Shift_R", "Control_L", "Control_R",
                  "Alt_L", "Alt_R", "Left", "Right", "Up", "Down",
                  "Home", "End", "Caps_Lock", "Tab"}

    def _schedule_search(self, event=None):
        """Debounced live search: one request 350ms after the last key."""
        if event is not None and event.keysym in self._SKIP_KEYS:
            return
        if self._debounce_id is not None:
            try:
                self.after_cancel(self._debounce_id)
            except Exception:
                pass
        self._debounce_id = self.after(350, self._debounced_search)

    def _debounced_search(self):
        self._debounce_id = None
        self.on_search()

    def on_search(self):
        self.page = 0
        self.load()

    def on_clear(self):
        self.search_entry.delete(0, "end")
        self.status_menu.set(  "All" )
        self.sort_menu.set(self._sort_options()[0][0])
        self.on_search()

    def on_previous(self):
        if self.page > 0:
            self.page -= 1
            self.load()

    def on_next(self):
        if self.page < self.total_pages - 1:
            self.page += 1
            self.load()

    def on_open(self):
        selection = self.tree.selection()
        if not selection:
            self.app.show_warning(
                  "Please select a complaint first." )
            return
        self.app.show_view("details", complaint_id=selection[0])

    # ------------------------------------------------------------------

    def on_new_complaint(self):
        """Open the submit-complaint form (customers only).

        The category list loads together with the table; make sure it
        is present first so the dialog never opens with an empty
        category menu.
        """
        if not self.app.session.is_customer:
            self.app.show_error(
                  "Only customers can submit complaints." )
            return

        if self.category_names:
            self._open_submit_dialog()
            return

        def work():
            return self.app.client.get("/api/categories")

        def on_categories(categories):
            self.category_names = {
                c["id"]: c["name"] for c in categories or []
            }
            self._open_submit_dialog()

        def on_error(error):
            self.app.show_error(getattr(error, "message", str(error)))

        self.app.run_in_background(work, on_categories, on_error)

    def _open_submit_dialog(self):
        if self._submit_dialog_open:
            return
        self._submit_dialog_open = True
        prev_focus = None
        try:
            prev_focus = self.app.focus_get()
        except Exception:
            pass
        dialog = ctk.CTkToplevel(self.app)
        dialog.title(  "Submit Complaint" )
        dialog.configure(fg_color=COLORS["bg"])
        dialog.grab_set()
        dialog.resizable(False, False)
        dialog.transient(self.app)

        inner = ctk.CTkFrame(dialog, fg_color="transparent")
        inner.pack(fill="both", expand=True, padx=28, pady=24)

        ctk.CTkLabel(inner, text=  "Submit a new complaint" ,
                     text_color=COLORS["text"],
                     font=FONT["h1"]).pack(anchor="w")
        ctk.CTkLabel(
            inner,
            text=  "Describe your issue - our team will get back to you." ,
            text_color=COLORS["subtext"], font=FONT["body"],
        ).pack(anchor="w", pady=(2, 16))

        ctk.CTkLabel(inner, text=  "Title" , text_color=COLORS["subtext"],
                     font=FONT["body"], anchor="w").pack(fill="x")
        title_entry = ctk.CTkEntry(
            inner, height=42, placeholder_text=  "Short summary" ,
            fg_color=COLORS["input"], border_color=COLORS["border"],
            text_color=COLORS["text"], corner_radius=10,
        )
        title_entry.pack(fill="x", pady=(3, 1))
        title_error_label = ctk.CTkLabel(
            inner, text="", text_color=COLORS["error"],
            font=FONT["small"], anchor="w", justify="left")
        title_error_label.pack(fill="x", pady=(0, 6))
        title_entry.bind(
            "<KeyRelease>",
            lambda _e: set_field_error(
                title_error_label, title_entry, ""))

        ctk.CTkLabel(inner, text=  "Category" ,
                     text_color=COLORS["subtext"], font=FONT["body"],
                     anchor="w").pack(fill="x")
        category_names = list(self.category_names.values())
        category_menu = ctk.CTkOptionMenu(
            inner, values=category_names or ["—"], height=40,
            fg_color=COLORS["input"], button_color=COLORS["primary"],
            dropdown_fg_color=COLORS["card"],
            text_color=COLORS["text"],
        )
        category_menu.pack(fill="x", pady=(3, 12))

        ctk.CTkLabel(inner, text=  "Description" ,
                     text_color=COLORS["subtext"], font=FONT["body"],
                     anchor="w").pack(fill="x")
        description_box = ctk.CTkTextbox(
            inner, height=140, fg_color=COLORS["input"],
            border_color=COLORS["border"], border_width=1,
            text_color=COLORS["text"], corner_radius=10,
        )
        description_box.pack(fill="x", pady=(3, 1))
        description_error_label = ctk.CTkLabel(
            inner, text="", text_color=COLORS["error"],
            font=FONT["small"], anchor="w", justify="left")
        description_error_label.pack(fill="x", pady=(0, 4))
        description_box.bind(
            "<KeyRelease>",
            lambda _e: set_field_error(
                description_error_label, description_box, ""))

        message_label = ctk.CTkLabel(inner, text="",
                                     text_color=COLORS["error"],
                                     font=FONT["body"], anchor="w")
        message_label.pack(fill="x")

        submitting = {"active": False}

        def close_dialog():
            self._submit_dialog_open = False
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
            title = title_entry.get().strip()
            description = description_box.get("1.0", "end").strip()
            category_name = category_menu.get()
            set_field_error(title_error_label, title_entry, "")
            set_field_error(description_error_label, description_box, "")
            first_invalid = None
            if not title:
                set_field_error(title_error_label, title_entry,
                                "Title is required.")
                first_invalid = title_entry
            if not description:
                set_field_error(description_error_label, description_box,
                                "Description is required.")
                if first_invalid is None:
                    first_invalid = description_box
            category_id = next(
                (cid for cid, name in self.category_names.items()
                 if name == category_name),
                None,
            )
            if first_invalid is not None:
                message_label.configure(
                    text=  "Please complete the highlighted fields." )
                first_invalid.focus_set()
                return
            if category_id is None:
                message_label.configure(text=  "Please choose a category." )
                return

            message_label.configure(text="")
            submitting["active"] = True
            submit_button.configure(state="disabled",
                                    text=  "Submitting..." )

            def work():
                return self.app.client.post(
                    "/api/complaints",
                    {
                        "title": title,
                        "description": description,
                        "categoryId": category_id,
                    },
                )

            def on_success(_complaint):
                close_dialog()
                self.app.show_success(
                      "Complaint submitted successfully." )
                self.page = 0
                self.load()

            def on_error(error):
                submitting["active"] = False
                submit_button.configure(state="normal",
                                        text=  "Submit Complaint" )
                if getattr(error, "status", None) is None:
                    message = self.app.friendly_message(error)
                else:
                    message = getattr(error, "message", str(error))
                message_label.configure(text=message)

            self.app.run_in_background(work, on_success, on_error)

        buttons = ctk.CTkFrame(inner, fg_color="transparent")
        buttons.pack(fill="x", pady=(10, 0))
        submit_button = primary_button(
            buttons,   "Submit Complaint" , command=submit,
            width=200, height=42,
        )
        submit_button.pack(side="left")
        ghost_button(buttons,   "Cancel" , command=close_dialog,
                     width=110, height=42).pack(side="right")
        dialog.protocol("WM_DELETE_WINDOW", close_dialog)
        dialog.bind("<Escape>", lambda _e: close_dialog())
        title_entry.bind("<Return>", lambda _e: submit())
        description_box.bind("<Control-Return>", lambda _e: submit())

        # Size the window to its content so the buttons are never
        # clipped, and center it over the main window.
        fit_dialog(dialog, self.app, 520)

        # Make sure the popup actually receives focus on every window
        # manager (some raise it only after the first idle tick).
        dialog.after(80, lambda: (
            dialog.lift(), dialog.focus_force(),
            title_entry.focus_set(),
        ))
