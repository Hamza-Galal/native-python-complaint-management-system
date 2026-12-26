"""Complaint details: information, role-based actions, history, SLA."""

import customtkinter as ctk

from components.buttons import ghost_button, primary_button
from components.dialogs import ask_confirm
from components.dialogs import ask_text as _ask_text_dialog
from components.tables import make_treeview
from theme import (
    ACTIVE_STATUSES, COLORS, FONT, PRIORITIES, STATUS_CHANGABLE,
    STATUS_COLORS, STATUS_TARGETS,
)
from utils import fit_dialog, format_date
from views.comments_view import CommentsSection


class ComplaintDetailsView(ctk.CTkScrollableFrame):
    """One complaint with every operation the backend supports for
    the current role (the backend re-checks each operation)."""

    def __init__(self, master, app):
        super().__init__(master, fg_color=COLORS["bg"], corner_radius=0)
        self.app = app
        self.complaint_id = None
        self.complaint = None
        self.category_names = {}
        self.agent_names = {}
        self.customer_names = {}
        self.agent_names_by_user = {}
        self.customer_names_by_user = {}
        self._combo_agents = []
        self._loading = False
        self._action_loading = False

        # --- header ---------------------------------------------------
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=28, pady=(22, 0))
        self.back_button = ghost_button(
            header,   "←  Back" ,
            command=lambda: self.app.show_view("complaints"),
            width=110, height=38)
        self.back_button.pack(side="left")
        ghost_button(header,   "Refresh" , command=self.reload,
                     width=110, height=38).pack(side="left", padx=(8, 0))
        self.status_badge = ctk.CTkLabel(
            header, text="", corner_radius=999, padx=14, pady=6,
            font=FONT["bold"],
        )
        self.status_badge.pack(side="right")
        self.title_label = ctk.CTkLabel(
            header, text=  "Complaint details" ,
            text_color=COLORS["text"], font=FONT["h1"],
        )
        self.title_label.pack(side="right", padx=(0, 14))

        # --- information card -----------------------------------------
        self.info_card = ctk.CTkFrame(
            self, fg_color=COLORS["card"], corner_radius=16,
            border_width=1, border_color=COLORS["border"],
        )
        self.info_card.pack(fill="x", padx=28, pady=(16, 0))
        self.info_grid = ctk.CTkFrame(self.info_card,
                                      fg_color="transparent")
        self.info_grid.pack(fill="x", padx=20, pady=(16, 4))
        self.sla_label = ctk.CTkLabel(
            self.info_card, text="", font=FONT["small"], anchor="w",
        )
        self.sla_label.pack(fill="x", padx=20)

        ctk.CTkLabel(self.info_card, text=  "Description" ,
                     text_color=COLORS["subtext"],
                     font=FONT["small"], anchor="w").pack(
            fill="x", padx=20, pady=(10, 2))
        self.description_box = ctk.CTkTextbox(
            self.info_card, height=90, fg_color=COLORS["input"],
            border_color=COLORS["border"], border_width=1,
            text_color=COLORS["text"], corner_radius=10,
            state="disabled",
        )
        self.description_box.pack(fill="x", padx=20, pady=(0, 18))

        # --- actions card ---------------------------------------------
        self.actions_card = ctk.CTkFrame(
            self, fg_color=COLORS["card"], corner_radius=16,
            border_width=1, border_color=COLORS["border"],
        )
        self.actions_card.pack(fill="x", padx=28, pady=(16, 0))
        ctk.CTkLabel(self.actions_card, text=  "Actions" ,
                     text_color=COLORS["text"], font=FONT["h2"]).pack(
            anchor="w", padx=18, pady=(14, 4))
        self.actions_body = ctk.CTkFrame(self.actions_card,
                                         fg_color="transparent")
        self.actions_body.pack(fill="x", padx=18, pady=(0, 16))

        # --- comments --------------------------------------------------
        self.comments_section = CommentsSection(self, self)
        self.comments_section.pack(fill="x", padx=28, pady=(16, 0))

        # --- history ---------------------------------------------------
        history_card = ctk.CTkFrame(
            self, fg_color=COLORS["card"], corner_radius=16,
            border_width=1, border_color=COLORS["border"],
        )
        history_card.pack(fill="x", padx=28, pady=(16, 28))
        ctk.CTkLabel(history_card, text=  "History" ,
                     text_color=COLORS["text"], font=FONT["h2"]).pack(
            anchor="w", padx=18, pady=(14, 6))
        tree_frame = ctk.CTkFrame(history_card, fg_color="transparent")
        tree_frame.pack(fill="x", padx=16, pady=(0, 16))
        columns = [
            ("when",   "When" , 145),
            ("change",   "Change" , 140),
            ("previous",   "From" , 150),
            ("new",   "To" , 150),
            ("reason",   "Reason" , 240),
        ]
        self.history_tree, _sb = make_treeview(tree_frame, columns,
                                               height=5)

    # ------------------------------------------------------------------

    def on_show(self, complaint_id=None, **_kwargs):
        if complaint_id and complaint_id != self.complaint_id:
            # Switching to another complaint: drop stale data so waits
            # never pass on the old one and the composer can never post
            # to the previously opened complaint.
            self.complaint = None
            self.comments_section.complaint_id = None
        if complaint_id:
            self.complaint_id = complaint_id
        self.reload()

    def refresh(self):
        self.reload()

    def focus_first(self):
        """Initial focus: Back button (safe landing spot on a details
        page whose action controls are rebuilt after every load)."""
        try:
            self.back_button.focus_set()
        except Exception:
            pass

    def reload(self):
        if not self.complaint_id or self._loading:
            return
        self._loading = True
        complaint_id = self.complaint_id
        is_admin = self.app.session.is_admin

        def work():
            complaint = self.app.client.get(
                f"/api/complaints/{complaint_id}")
            history = self.app.client.get(
                f"/api/complaints/{complaint_id}/history")
            categories = self.app.client.get("/api/categories")
            agents = self.app.client.get("/api/agents") \
                if is_admin else []
            customers = self.app.client.get("/api/customers") \
                if is_admin else []
            # SLA is only visible to admins / the assigned agent.
            try:
                sla = self.app.client.get(
                    f"/api/complaints/{complaint_id}/sla")
            except Exception:
                sla = None
            return (complaint, history, categories, agents, customers,
                    sla)

        def on_success(result):
            self._loading = False
            (self.complaint, history, categories, agents, customers,
             sla) = result
            self.category_names = {
                c["id"]: c["name"] for c in categories or []}
            self.agent_names = {a["id"]: a["name"] for a in agents or []}
            self.agent_names_by_user = {
                a.get("userId"): a["name"] for a in agents or []}
            self.customer_names = {
                c["id"]: f"{c['name']} <{c['email']}>"
                for c in customers or []}
            self.customer_names_by_user = {
                c.get("userId"): c["name"] for c in customers or []}

            self._render_info()
            self._render_sla(sla)
            self._render_actions()
            self._render_history(history)
            self.comments_section.load(self.complaint_id)

        def on_error(error):
            self._loading = False
            self.app.show_error(error)

        self.app.run_in_background(work, on_success, on_error)

    def on_comment_added(self):
        """CommentsSection hook: reload status/history after a post."""
        self.reload()

    def resolve_user_name(self, user_id):
        """Best-effort author names for admins (admin-only lists)."""
        return (self.customer_names_by_user.get(user_id)
                or self.agent_names_by_user.get(user_id))

    # ------------------------------------------------------------------

    def _render_info(self):
        complaint = self.complaint
        for child in self.info_grid.winfo_children():
            child.destroy()

        self.title_label.configure(
            text=complaint.get("title", "Complaint"))
        status = complaint.get("status", "")
        self.status_badge.configure(
            text=status,
            fg_color=STATUS_COLORS.get(status, COLORS["card"]),
            text_color=COLORS["on_primary"],
        )

        session = self.app.session
        user = session.user or {}
        customer_id = complaint.get("customerId")
        if session.is_customer and user.get("customerId") == customer_id:
            customer_text =   "You ({name})" .format(name=user.get("email", ""))
        elif session.is_admin:
            customer_text = self.customer_names.get(
                customer_id, customer_id or "—")
        else:
            customer_text = customer_id or "—"

        agent_id = complaint.get("assignedAgentId")
        if not agent_id:
            agent_text =   "Not assigned" 
        elif session.is_agent and user.get("agentId") == agent_id:
            agent_text =   "You" 
        else:
            agent_text = self.agent_names.get(agent_id,   "Assigned" )

        rows = (
            (  "Complaint ID" , complaint.get("id", "")),
            (  "Category" , self.category_names.get(
                complaint.get("categoryId"), "—")),
            (  "Priority" , complaint.get("priority", "")),
            (  "Customer" , customer_text),
            (  "Assigned agent" , agent_text),
            (  "Created" , format_date(complaint.get("createdAt"))),
            (  "Updated" , format_date(complaint.get("updatedAt"))),
            (  "First response" ,
             format_date(complaint.get("firstResponseAt"))),
            (  "Resolved" , format_date(complaint.get("resolvedAt"))),
            (  "Closed" , format_date(complaint.get("closedAt"))),
        )
        self.info_grid.grid_columnconfigure((0, 1, 2, 3, 4, 5),
                                            weight=1)
        for index, (label, value) in enumerate(rows):
            cell_row, cell_col = divmod(index, 3)
            ctk.CTkLabel(
                self.info_grid, text=label,
                text_color=COLORS["subtext"], font=FONT["small"],
                anchor="w",
            ).grid(row=cell_row * 2, column=cell_col * 2,
                   sticky="w", padx=(0, 4), pady=(0, 2))
            ctk.CTkLabel(
                self.info_grid, text=str(value),
                text_color=COLORS["text"], font=FONT["body"],
                anchor="w",
            ).grid(row=cell_row * 2 + 1, column=cell_col * 2,
                   sticky="w", padx=(0, 18), pady=(0, 10))

        self.description_box.configure(state="normal")
        self.description_box.delete("1.0", "end")
        self.description_box.insert(
            "1.0", complaint.get("description", ""))
        self.description_box.configure(state="disabled")

    def _render_sla(self, sla):
        if not sla:
            self.sla_label.configure(text="")
            return
        state =   "OVERDUE"  if sla.get("overdue") else   "on track" 
        color = (COLORS["error"] if sla.get("overdue")
                 else COLORS["success"])
        text =   "SLA: {state}  ·  target {hours}h  ·  deadline {deadline}" .format(
            state=state, hours=sla.get("targetHours"),
            deadline=format_date(sla.get("deadline")))
        hours = sla.get("hoursRemaining")
        if hours is not None:
            text += "  ·  " +   "{hours}h remaining" .format(hours=hours)
        self.sla_label.configure(text=text, text_color=color)

    # ------------------------------------------------------------------

    def _clear_actions(self):
        for child in self.actions_body.winfo_children():
            child.destroy()
        self._combo_agents = []

    def _render_actions(self):
        self._clear_actions()
        complaint = self.complaint
        session = self.app.session
        status = complaint.get("status")
        role = session.role
        user = session.user or {}

        can_manage = (
            role == "ADMIN"
            or (role == "AGENT" and user.get("agentId")
                and user.get("agentId") == complaint.get("assignedAgentId"))
        )
        is_owner = (
            role == "CUSTOMER" and user.get("customerId")
            and user.get("customerId") == complaint.get("customerId")
        )
        is_admin = role == "ADMIN"

        if status in ("CLOSED", "REJECTED"):
            ctk.CTkLabel(
                self.actions_body,
                text=  "This complaint is final - no further actions are available." ,
                text_color=COLORS["subtext"], font=FONT["body"],
            ).pack(anchor="w")
            return

        # --- status change --------------------------------------------
        if can_manage and status in STATUS_CHANGABLE:
            row = ctk.CTkFrame(self.actions_body, fg_color="transparent")
            row.pack(fill="x", pady=4)
            ctk.CTkLabel(row, text=  "New status" ,
                         text_color=COLORS["subtext"],
                         font=FONT["body"]).pack(side="left")
            status_menu = ctk.CTkOptionMenu(
                row, values=STATUS_TARGETS, width=170, height=36,
                fg_color=COLORS["input"],
                button_color=COLORS["primary"],
                dropdown_fg_color=COLORS["card"],
                text_color=COLORS["text"],
            )
            status_menu.set(STATUS_TARGETS[0])
            status_menu.pack(side="left", padx=(8, 14))
            ctk.CTkLabel(row, text=  "Reason" ,
                         text_color=COLORS["subtext"],
                         font=FONT["body"]).pack(side="left")
            reason_entry = ctk.CTkEntry(
                row, width=140, height=36,
                placeholder_text="required for REJECTED / WAITING",
                fg_color=COLORS["input"],
                border_color=COLORS["border"],
                text_color=COLORS["text"], corner_radius=8,
            )
            reason_entry.pack(side="left", padx=(8, 12), expand=True, fill="x")
            primary_button(
                row,   "Update Status" ,
                command=lambda: self._update_status(
                    status_menu.get(), reason_entry.get()),
                width=140, height=36,
            ).pack(side="left")

        # --- priority --------------------------------------------------
        if can_manage and status in ACTIVE_STATUSES:
            row = ctk.CTkFrame(self.actions_body, fg_color="transparent")
            row.pack(fill="x", pady=4)
            ctk.CTkLabel(row, text=  "Priority" ,
                         text_color=COLORS["subtext"],
                         font=FONT["body"]).pack(side="left")
            priority_menu = ctk.CTkOptionMenu(
                row, values=PRIORITIES, width=140, height=36,
                fg_color=COLORS["input"],
                button_color=COLORS["primary"],
                dropdown_fg_color=COLORS["card"],
                text_color=COLORS["text"],
            )
            priority_menu.set(complaint.get("priority", "MEDIUM"))
            priority_menu.pack(side="left", padx=(8, 12))
            primary_button(
                row,   "Update Priority" ,
                command=lambda: self._update_priority(
                    priority_menu.get()),
                width=160, height=36,
            ).pack(side="left")

        # --- assignment (admin) ---------------------------------------
        if is_admin and status in ACTIVE_STATUSES:
            row = ctk.CTkFrame(self.actions_body, fg_color="transparent")
            row.pack(fill="x", pady=4)
            ctk.CTkLabel(row, text=  "Assign to" ,
                         text_color=COLORS["subtext"],
                         font=FONT["body"]).pack(side="left")
            agent_menu = ctk.CTkOptionMenu(
                row, width=240, height=36,
                fg_color=COLORS["input"],
                button_color=COLORS["primary"],
                dropdown_fg_color=COLORS["card"],
                text_color=COLORS["text"],
                values=[  "Loading agents..." ],
            )
            agent_menu.pack(side="left", padx=(8, 12))
            primary_button(
                row,   "Assign" ,
                command=lambda: self._assign(agent_menu),
                width=110, height=36,
            ).pack(side="left")
            ghost_button(
                row,   "Unassign" , command=self._unassign,
                width=120, height=36,
            ).pack(side="left", padx=(6, 0))
            self._fill_agent_menu(agent_menu)

        # --- resolve ---------------------------------------------------
        if (can_manage and status == "IN_PROGRESS"
                and complaint.get("assignedAgentId")):
            primary_button(
                self.actions_body,   "Resolve complaint..." ,
                command=self._resolve, width=220, height=40,
            ).pack(anchor="w", pady=6)

        # --- close (admin) ---------------------------------------------
        if is_admin and status == "RESOLVED":
            primary_button(
                self.actions_body,   "Close complaint" ,
                command=self._close, width=200, height=40,
            ).pack(anchor="w", pady=6)

        # --- reopen (owner or admin) -----------------------------------
        if status == "RESOLVED" and (is_admin or is_owner):
            primary_button(
                self.actions_body,   "Reopen complaint..." ,
                command=self._reopen, width=220, height=40,
            ).pack(anchor="w", pady=6)

        # --- feedback (owner) -------------------------------------------
        if is_owner and status in ("RESOLVED", "CLOSED"):
            row = ctk.CTkFrame(self.actions_body, fg_color="transparent")
            row.pack(fill="x", pady=6)
            ctk.CTkLabel(row, text=  "Your rating" ,
                         text_color=COLORS["subtext"],
                         font=FONT["body"]).pack(side="left")
            rating_menu = ctk.CTkOptionMenu(
                row, values=["1", "2", "3", "4", "5"], width=80,
                height=36, fg_color=COLORS["input"],
                button_color=COLORS["primary"],
                dropdown_fg_color=COLORS["card"],
                text_color=COLORS["text"],
            )
            rating_menu.set("5")
            rating_menu.pack(side="left", padx=(8, 14))
            feedback_entry = ctk.CTkEntry(
                row, width=300, height=36,
                placeholder_text=  "Optional comment..." ,
                fg_color=COLORS["input"],
                border_color=COLORS["border"],
                text_color=COLORS["text"], corner_radius=8,
            )
            feedback_entry.pack(side="left", padx=(0, 12))
            primary_button(
                row,   "Submit Feedback" ,
                command=lambda: self._submit_feedback(
                    rating_menu.get(), feedback_entry.get()),
                width=160, height=36,
            ).pack(side="left")

    def _fill_agent_menu(self, menu):
        def work():
            return self.app.client.get("/api/agents")

        def on_success(agents):
            active = [a for a in (agents or []) if a.get("active")]
            self._combo_agents = active
            menu.configure(values=[
                f"{a['name']} <{a['email']}>" for a in active]
                or [  "No active agents" ])
            if active:
                menu.set(f"{active[0]['name']} <{active[0]['email']}>")

        def on_error(error):
            self.app.show_error(error)

        self.app.run_in_background(work, on_success, on_error)

    # ------------------------------------------------------------------
    # Action callbacks (each runs the network call off-thread)
    # ------------------------------------------------------------------

    def _set_actions_enabled(self, enabled):
        """Disable every action control while an action is in flight."""
        state = "normal" if enabled else "disabled"

        def walk(widget):
            try:
                name = type(widget).__name__
                if "Button" in name or "OptionMenu" in name:
                    widget.configure(state=state)
            except Exception:
                pass
            for child in widget.winfo_children():
                walk(child)

        try:
            walk(self.actions_body)
        except Exception:
            pass

    def _run_action(self, work, success_message):
        if self._action_loading:
            return  # one mutation at a time; Enter/clicks are ignored
        self._action_loading = True
        self._set_actions_enabled(False)

        def on_success(_result):
            self._action_loading = False
            self._set_actions_enabled(True)
            self.app.show_success(success_message)
            self.reload()

        def on_error(error):
            self._action_loading = False
            self._set_actions_enabled(True)
            self.app.show_error(error)

        self.app.run_in_background(work, on_success, on_error)

    def _update_status(self, status, reason):
        body = {"status": status}
        if reason.strip():
            body["reason"] = reason.strip()
        self._run_action(
            lambda: self.app.client.patch(
                f"/api/complaints/{self.complaint_id}/status", body),
              "Status changed to {status}" .format(status=status) + ".",
        )

    def _update_priority(self, priority):
        self._run_action(
            lambda: self.app.client.patch(
                f"/api/complaints/{self.complaint_id}/priority",
                {"priority": priority}),
              "Priority changed to {priority}" .format(priority=priority) + ".",
        )

    def _assign(self, menu):
        selection = menu.get()
        agent = next(
            (a for a in self._combo_agents
             if f"{a['name']} <{a['email']}>" == selection),
            None,
        )
        if agent is None:
            self.app.show_warning(  "Please select an agent first." )
            return
        self._run_action(
            lambda: self.app.client.patch(
                f"/api/complaints/{self.complaint_id}/assign",
                {"agentId": agent["id"]}),
              "Complaint assigned to {name}" .format(name=agent["name"]) + ".",
        )

    def _unassign(self):
        if not ask_confirm(
            self.app,
              "Unassign agent?" ,
            "The assigned agent will be removed from this complaint. "
            "You can assign another agent afterwards.",
            confirm_label="Unassign",
        ):
            return
        self._run_action(
            lambda: self.app.client.patch(
                f"/api/complaints/{self.complaint_id}/unassign"),
              "Complaint unassigned." ,
        )

    def _resolve(self):
        details = self._ask_text(  "Resolve Complaint" ,
                                   "Resolution details:" )
        if details is None:
            return
        if not ask_confirm(
            self.app,
              "Resolve complaint?" ,
            "Mark this complaint as resolved with the details you "
            "entered? The customer will be notified.",
            confirm_label="Resolve complaint",
        ):
            return
        self._run_action(
            lambda: self.app.client.post(
                f"/api/complaints/{self.complaint_id}/resolve",
                {"resolutionDetails": details}),
              "Complaint resolved." ,
        )

    def _close(self):
        if not ask_confirm(
            self.app,
              "Close complaint?" ,
            "Close this complaint permanently? It can never be "
            "reopened, and no further comments or actions will "
            "be possible.",
            confirm_label="Close complaint",
            danger=True,
        ):
            return
        self._run_action(
            lambda: self.app.client.post(
                f"/api/complaints/{self.complaint_id}/close"),
              "Complaint closed." ,
        )

    def _reopen(self):
        reason = self._ask_text(  "Reopen Complaint" ,
                                  "Reason for reopening:" )
        if reason is None:
            return
        if not ask_confirm(
            self.app,
              "Reopen complaint?" ,
            "Reopen this complaint with the reason you entered? "
            "It becomes active again for the assigned agent.",
            confirm_label="Reopen complaint",
        ):
            return
        self._run_action(
            lambda: self.app.client.post(
                f"/api/complaints/{self.complaint_id}/reopen",
                {"reason": reason}),
              "Complaint reopened." ,
        )

    def _submit_feedback(self, rating, comment):
        body = {"rating": int(rating)}
        if comment.strip():
            body["comment"] = comment.strip()
        self._run_action(
            lambda: self.app.client.post(
                f"/api/complaints/{self.complaint_id}/feedback", body),
              "Thank you for your feedback!" ,
        )

    def _ask_text(self, title, prompt):
        """Modal dialog returning text, or None when cancelled."""
        return _ask_text_dialog(self.app, title, prompt)

    # ------------------------------------------------------------------

    def _render_history(self, records):
        self.history_tree.delete(*self.history_tree.get_children())
        my_id = (self.app.session.user or {}).get("id")
        for record in records or []:
            actor = record.get("actorUserId") or "system"
            if actor == my_id:
                actor =   "You" 
            self.history_tree.insert(
                "", "end",
                tags=(),
                values=(
                    format_date(record.get("createdAt")),
                    record.get("changeType", ""),
                    record.get("previousValue") or "—",
                    record.get("newValue") or "—",
                    f"{record.get('reason') or '—'}  ({actor})",
                ),
            )
