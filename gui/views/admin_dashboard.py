"""ADMIN dashboard: real report data, SLA overview and system info."""

import customtkinter as ctk

from components.cards import InfoCard, StatCard
from components.tables import make_treeview, setup_style
from theme import COLORS, FONT, PRIORITY_COLORS


class AdminDashboard(ctk.CTkScrollableFrame):
    """Report statistics from /api/reports/* plus system information."""

    def __init__(self, master, app):
        super().__init__(master, fg_color=COLORS["bg"], corner_radius=0)
        self.app = app
        self._loading = False

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=28, pady=(24, 0))
        ctk.CTkLabel(
            header, text=  "System overview" ,
            text_color=COLORS["text"], font=FONT["h1"],
        ).pack(side="left")
        ctk.CTkLabel(
            header, text=  "All complaints across the platform" ,
            text_color=COLORS["subtext"], font=FONT["body"],
        ).pack(side="right")

        # --- main statistic cards ------------------------------------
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

        # --- second row: priorities + system info --------------------
        second_row = ctk.CTkFrame(self, fg_color="transparent")
        second_row.pack(fill="x", padx=28, pady=(16, 0))
        second_row.grid_columnconfigure(0, weight=3)
        second_row.grid_columnconfigure(1, weight=2)

        self.priority_card = InfoCard(second_row,   "Complaints by priority" )
        self.priority_card.grid(row=0, column=0, sticky="nsew",
                                padx=(0, 8))
        self.priority_labels = {}
        priority_row = ctk.CTkFrame(self.priority_card,
                                    fg_color="transparent")
        priority_row.pack(fill="x", padx=18, pady=(4, 16))
        for priority in ("LOW", "MEDIUM", "HIGH", "URGENT"):
            box = ctk.CTkFrame(priority_row, fg_color=COLORS["card_alt"],
                               corner_radius=10)
            box.pack(side="left", expand=True, fill="x", padx=(0, 8))
            ctk.CTkLabel(
                box, text=priority, text_color=PRIORITY_COLORS[priority],
                font=FONT["small"],
            ).pack(anchor="w", padx=12, pady=(8, 0))
            value = ctk.CTkLabel(box, text="…", text_color=COLORS["text"],
                                 font=FONT["h2"])
            value.pack(anchor="w", padx=12, pady=(0, 8))
            self.priority_labels[priority] = value

        self.system_card = InfoCard(second_row,   "System information" )
        self.system_card.grid(row=0, column=1, sticky="nsew",
                              padx=(8, 0))
        self.system_lines = {}
        for key, label in (
            ("backend",   "Backend" ),
            ("health",   "Health" ),
            (  "overdue" ,   "Overdue (SLA)" ),
            ("agents",   "Registered agents" ),
        ):
            row = ctk.CTkFrame(self.system_card, fg_color="transparent")
            row.pack(fill="x", padx=18, pady=2)
            ctk.CTkLabel(
                row, text=label + ":", text_color=COLORS["subtext"],
                font=FONT["body"], width=130, anchor="w",
            ).pack(side="left")
            value = ctk.CTkLabel(
                row, text="…", text_color=COLORS["text"],
                font=FONT["bold"], anchor="w",
            )
            value.pack(side="left", fill="x", expand=True)
            self.system_lines[key] = value
        ctk.CTkFrame(self.system_card, fg_color="transparent",
                     height=8).pack()

        # --- agent performance ---------------------------------------
        perf_card = InfoCard(self,   "Agent performance" )
        perf_card.pack(fill="both", expand=True, padx=28, pady=(16, 28))

        tree_frame = ctk.CTkFrame(perf_card, fg_color="transparent")
        tree_frame.pack(fill="both", expand=True, padx=16, pady=(4, 16))
        setup_style()
        columns = [
            ("name",   "Agent" , 200),
            ("assigned",   "Assigned" , 110),
            ("active",   "Active" , 110),
            ("resolved",   "Resolved" , 110),
            ("rating",   "Avg rating" , 110),
            ("hours",   "Avg resolution (h)" , 150),
        ]
        self.perf_tree, _sb = make_treeview(tree_frame, columns,
                                            height=6)

    # ------------------------------------------------------------------

    def focus_first(self):
        try:
            self.perf_tree.focus_set()
        except Exception:
            pass

    def on_show(self):
        if self._loading:
            return
        self._loading = True
        for card in self.cards.values():
            card.set_value("…")
        for label in self.priority_labels.values():
            label.configure(text="…")
        for line in self.system_lines.values():
            line.configure(text="…")
        self.perf_tree.delete(*self.perf_tree.get_children())

        def work():
            summary = self.app.client.get("/api/reports/summary")
            priorities = self.app.client.get("/api/reports/by-priority")
            performance = self.app.client.get(
                "/api/reports/agent-performance"
            )
            overdue = self.app.client.get(
                "/api/complaints/overdue", params={"size": "1"}
            )
            try:
                health = self.app.client.get("/api/health")
            except Exception:
                health = {"status": "UNREACHABLE"}
            return summary, priorities, performance, overdue, health

        def on_success(result):
            self._loading = False
            summary, priorities, performance, overdue, health = result

            active_statuses = (
                "submitted", "underReview", "inProgress",
                "waitingForCustomer", "reopened",
            )
            open_count = sum(summary.get(key, 0)
                             for key in active_statuses)
            self.cards["total"].set_value(
                summary.get("totalComplaints", 0))
            self.cards["open"].set_value(open_count)
            self.cards["in_progress"].set_value(
                summary.get("inProgress", 0))
            self.cards["resolved"].set_value(summary.get("resolved", 0))

            for item in priorities:
                priority = item.get("priority")
                if priority in self.priority_labels:
                    self.priority_labels[priority].configure(
                        text=str(item.get("count", 0))
                    )

            self.system_lines["backend"].configure(
                text=self.app.client.base_url)
            self.system_lines["health"].configure(
                text=str(health.get("status", "?")),
                text_color=(
                    COLORS["success"]
                    if health.get("status") == "UP"
                    else COLORS["error"]
                ),
            )
            self.system_lines[  "overdue" ].configure(
                text=str(overdue.get("totalElements", 0)))
            self.system_lines["agents"].configure(
                text=str(len(performance)))

            self.perf_tree.delete(*self.perf_tree.get_children())
            if not performance:
                self.perf_tree.insert(
                    "", "end", values=(  "No agents registered yet." ,
                                       "", "", "", "", ""))
            for agent in performance:
                rating = agent.get("averageRating")
                hours = agent.get("averageResolutionHours")
                self.perf_tree.insert(
                    "", "end",
                    values=(
                        agent.get("name", ""),
                        agent.get("assignedTotal", 0),
                        agent.get("activeComplaints", 0),
                        agent.get("resolvedCount", 0),
                        "—" if rating is None else rating,
                        "—" if hours is None else hours,
                    ),
                )

        def on_error(error):
            self._loading = False
            self.app.show_toast(
                "error", self.app.friendly_message(error),
                retry_label="Retry", action_cmd=self.on_show)

        self.app.run_in_background(work, on_success, on_error)
