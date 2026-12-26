"""CUSTOMER dashboard: own complaint statistics and recent activity."""

import customtkinter as ctk

from components.buttons import primary_button
from components.cards import InfoCard, StatCard
from components.tables import insert_complaint_row, make_treeview
from theme import COLORS, FONT, STATUS_COLORS
from views import compute_stats


class CustomerDashboard(ctk.CTkScrollableFrame):
    """Summary cards + latest complaints for the logged-in customer."""

    def __init__(self, master, app):
        super().__init__(master, fg_color=COLORS["bg"], corner_radius=0)
        self.app = app
        self.complaints = {}
        self._loading = False

        # --- quick action --------------------------------------------
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=28, pady=(24, 0))
        ctk.CTkLabel(
            header, text=  "Your complaints at a glance" ,
            text_color=COLORS["text"], font=FONT["h1"],
        ).pack(side="left")
        primary_button(
            header,   "+  Submit Complaint" ,
            command=lambda: self.app.show_view("complaints",
                                               action="new"),
            width=210,
        ).pack(side="right")

        # --- statistic cards -----------------------------------------
        cards_row = ctk.CTkFrame(self, fg_color="transparent")
        cards_row.pack(fill="x", padx=28, pady=(18, 0))
        cards_row.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.cards = {}
        definitions = (
            ("total",   "Total complaints" , COLORS["primary"]),
            ("open",   "Open complaints" , COLORS["warning"]),
            ("in_progress",   "In progress" , COLORS["info"]),
            ("resolved",   "Resolved" , COLORS["success"]),
        )
        for index, (key, title, accent) in enumerate(definitions):
            card = StatCard(cards_row, title, "…", accent=accent)
            card.grid(row=0, column=index, sticky="ew",
                      padx=(0 if index == 0 else 8, 0))
            self.cards[key] = card

        # --- recent complaints ---------------------------------------
        recent = InfoCard(self,   "Recent complaints" )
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
            recent, text=  "No complaints yet - submit your first one!" ,
            text_color=COLORS["subtext"], font=FONT["body"],
        )
        self.empty_label.pack(pady=(0, 8))

        # Prominent call-to-action while the customer has no complaints.
        self.empty_button = primary_button(
            recent,   "+  Submit your first complaint" ,
            command=lambda: self.app.show_view("complaints",
                                               action="new"),
            width=280, height=44,
        )

    # ------------------------------------------------------------------

    def focus_first(self):
        try:
            if self.empty_button.winfo_ismapped():
                self.empty_button.focus_set()
            else:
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
            # The backend returns only this customer's complaints.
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
            if complaints:
                self.empty_label.configure(text="")
                self.empty_button.pack_forget()
            else:
                self.empty_label.configure(
                    text=  "No complaints yet - submit your first one!" ,
                    text_color=COLORS["subtext"],
                )
                self.empty_button.pack(pady=(0, 18))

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
