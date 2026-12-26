"""Dark-styled ttk.Treeview helpers with colored status/priority tags."""

from tkinter import ttk

from theme import COLORS, FONT, PRIORITY_COLORS, STATUS_COLORS

STYLE_READY = False


def setup_style():
    """Configure the shared dark ttk style (idempotent)."""
    global STYLE_READY
    if STYLE_READY:
        return
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass

    # Custom style names need their layout copied from the base widget
    # (ttk's built-in style for the notebook is "TNotebook").
    for custom, base in (("Dark.Notebook", "TNotebook"),
                         ("Dark.Treeview", "Treeview")):
        try:
            style.layout(custom, style.layout(base))
        except Exception:
            pass

    style.configure(
        "Dark.Treeview",
        background=COLORS["card"],
        fieldbackground=COLORS["card"],
        foreground=COLORS["text"],
        borderwidth=0,
        rowheight=30,
        font=FONT["body"],
        padding=(6, 4),
    )
    style.configure(
        "Dark.Treeview.Heading",
        background=COLORS["sidebar"],
        foreground=COLORS["subtext"],
        font=FONT["bold"],
        borderwidth=0,
        relief="flat",
        padding=(6, 8),
    )
    style.map(
        "Dark.Treeview",
        background=[("selected", COLORS["primary"])],
        foreground=[("selected", "#FFFFFF")],
    )
    style.map(
        "Dark.Treeview.Heading",
        background=[("active", COLORS["hover"])],
    )
    style.configure(
        "Dark.Notebook",
        background=COLORS["bg"],
        borderwidth=0,
    )
    style.configure(
        "Dark.Notebook.Tab",
        background=COLORS["card"],
        foreground=COLORS["subtext"],
        padding=(16, 8),
        font=FONT["body"],
    )
    style.map(
        "Dark.Notebook.Tab",
        background=[("selected", COLORS["primary"])],
        foreground=[("selected", "#FFFFFF")],
    )
    STYLE_READY = True


def make_treeview(master, columns, height=12):
    """Create a dark Treeview with vertical + horizontal scrollbars.

    columns: list of (key, heading, width)
    The widgets are gridded inside `master` (weight=1) so narrow
    windows scroll sideways instead of clipping columns.
    Returns (tree, vertical scrollbar).
    """
    setup_style()
    master.grid_rowconfigure(0, weight=1)
    master.grid_columnconfigure(0, weight=1)
    tree = ttk.Treeview(
        master,
        columns=[key for key, _, _ in columns],
        show="headings",
        height=height,
        selectmode="browse",
        style="Dark.Treeview",
    )
    for key, heading, width in columns:
        tree.heading(key, text=heading)
        tree.column(key, width=width, anchor="w", stretch=True)

    # Status / priority color tags
    for status, color in STATUS_COLORS.items():
        tree.tag_configure(status, foreground=color)
    for priority, color in PRIORITY_COLORS.items():
        tree.tag_configure(f"p_{priority}", foreground=color)

    vsb = ttk.Scrollbar(master, orient="vertical", command=tree.yview)
    hsb = ttk.Scrollbar(master, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
    tree.grid(row=0, column=0, sticky="nsew")
    vsb.grid(row=0, column=1, sticky="ns")
    hsb.grid(row=1, column=0, sticky="ew")
    return tree, vsb


def insert_complaint_row(tree, complaint, category_names, agent_names,
                         iid=None):
    """Insert one complaint row with colored status and priority."""
    status = complaint.get("status", "")
    priority = complaint.get("priority", "")
    agent_id = complaint.get("assignedAgentId")
    if not agent_id:
        assigned = "—"
    elif agent_id in agent_names:
        assigned = agent_names[agent_id]
    else:
        assigned =   "Assigned" 

    cid = complaint.get("id", "")
    short_id = cid[:8] + "…" if len(cid) > 8 else cid
    return tree.insert(
        "",
        "end",
        iid=iid or complaint["id"],
        values=(
            short_id,
            complaint.get("title", ""),
            category_names.get(complaint.get("categoryId"), "—"),
            status,
            priority,
            (complaint.get("createdAt") or "")[:10],
            assigned,
        ),
        tags=(status, f"p_{priority}"),
    )
