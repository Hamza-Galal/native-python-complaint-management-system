"""AGENT dashboard: statistics over complaints assigned to this agent."""

import customtkinter as ctk

from components.cards import InfoCard, StatCard
from components.tables import make_treeview
from theme import COLORS, FONT
from views import compute_stats


class AgentDashboard(ctk.CTkScrollableFrame):
    """Summary cards + latest assigned complaints for the agent."""

    def __init__(self, master, app):
        super().__init__(master, fg_color=COLORS["bg"], corner_radius=0)
        self.app = app
        self.complaints = {}
        self._loading = False

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=28, pady=(24, 0))
        ctk.CTkLabel(
            header, text=  "Your assigned work" ,
            text_color=COLORS["text"], font=FONT["h1"],
        ).pack(side="left")
        ctk.CTkLabel(
            header,
            text=  "Complaints assigned to you by an administrator" ,
            text_color=COLORS["subtext"], font=FONT["body"],
        ).pack(side="right")

        # --- statistic cards -----------------------------------------
        cards_row = ctk.CTkFrame(self, fg_color="transparent")
        cards_row.pack(fill="x", padx=28, pady=(18, 0))
        cards_row.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.cards = {}
        definitions = (
            ("total",   "Assigned total" , COLORS["primary"]),
            ("open",   "Active" , COLORS["warning"]),
            ("in_progress",   "In progress" , COLORS["info"]),
            ("resolved",   "Resolved" , COLORS["success"]),
        )
        for index, (key, title, accent) in enumerate(definitions):
            card = StatCard(cards_row, title, "…", accent=accent)
            card.grid(row=0, column=index, sticky="ew",
                      padx=(0 if index == 0 else 8, 0))
            self.cards[key] = card

        # --- latest assigned complaints ------------------------------
        recent = InfoCard(self,   "Latest assigned complaints" )
        recent.pack(fill="both", expand=True, padx=28, pady=(18, 28))

        tree_frame = ctk.CTkFrame(recent, fg_color="transparent")
        tree_frame.pack(fill="both", expand=True, padx=16, pady=(4, 16))

        columns = [
            ("title",   "Title" , 320),
            ("status",   "Status" , 170),
            ("priority",   "Priority" , 110),
            ("created",   "Created" , 120),
        ]
        self.tree, _sb = make_treeview(tree_frame, columns, height=7)
        self.tree.bind("<Double-1>", self._open_selected)
        self.tree.bind("<Return>", lambda _e: self._open_selected())
        self.tree.bind("<space>", lambda _e: self._open_selected())

        self.empty_label = ctk.CTkLabel(
            recent, text=  "No complaints assigned to you yet." ,
            text_color=COLORS["subtext"], font=FONT["body"],
        )
        self.empty_label.pack(pady=(0, 18))

    # ------------------------------------------------------------------

    def focus_first(self):
        try:
            self.tree.focus_set()
        except Exception:
            pass

    def on_show(self):
        if self._loading:
            return
        self._loading = True
        for card in self.cards.values():
            card.set_value("…")
        self.tree.delete(*self.tree.get_children())

        def work():
            # Backend returns only complaints assigned to this agent.
            return self.app.client.get(
                "/api/complaints",
                params={"page": "0", "size": "100",
                        "sortBy": "createdAt", "sortDirection": "DESC"},
            )

        def on_success(result):
            self._loading = False
            complaints = result.get("content", [])
            stats = compute_stats(complaints)
            for key, card in self.cards.items():
                card.set_value(stats.get(key, 0))

            self.complaints = {c["id"]: c for c in complaints}
            self.tree.delete(*self.tree.get_children())
            for complaint in complaints[:7]:
                status = complaint.get("status", "")
                self.tree.insert(
                    "", "end", iid=complaint["id"], tags=(status,),
                    values=(
                        complaint.get("title", ""),
                        status,
                        complaint.get("priority", ""),
                        (complaint.get("createdAt") or "")[:10],
                    ),
                )
            self.empty_label.configure(
                text="" if complaints else
                  "No complaints assigned to you yet." ,
            )

        def on_error(error):
            self._loading = False
            self.app.show_toast(
                "error", self.app.friendly_message(error),
                retry_label="Retry", action_cmd=self.on_show)

        self.app.run_in_background(work, on_success, on_error)

    def _open_selected(self, _event=None):
        selection = self.tree.selection()
        if selection:
            self.app.show_view("details", complaint_id=selection[0])
