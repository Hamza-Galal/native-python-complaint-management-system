"""Design tokens: colors, status/priority accents and fonts.

Premium dark "liquid glass" palette. Every view and component reads
its colors from here so the whole application stays visually
consistent. (CustomTkinter has no native blur - the glass feel comes
from layered surfaces, hairline borders, rounded corners and the
soft-glow backdrop image, not from fake transparency.)
"""

COLORS = {
    # --- core surfaces (spec palette) ---
    "bg":        "#10131C",   # deep navy background
    "sidebar":   "#171C28",   # sidebar / chrome
    "card":      "#1C2230",   # frosted surface (cards, panels)
    "card_alt":  "#232A3B",   # raised elements / incoming bubbles
    # --- accents ---
    "primary":   "#7167F8",   # main accent
    "secondary": "#A78BFA",   # secondary accent
    "primary_hover": "#5F55E8",
    # --- text ---
    "text":      "#E8ECF5",   # main text
    "subtext":   "#9AA4B5",   # muted text
    "on_primary": "#FFFFFF",  # text on accent fills
    # --- semantic ---
    "success":   "#22C55E",
    "warning":   "#F59E0B",
    "error":     "#EF4444",
    # --- glass edges & controls ---
    "border":    "#2E3750",   # hairline glass border
    "input":     "#141826",   # inset field background
    "hover":     "#262E42",   # subtle hover fill
    "mine":      "#4A41C7",   # my own comment bubble
    "info":      "#38BDF8",   # informational accent
    # --- internal-notes (amber, staff only) ---
    "internal_bg":     "#241F14",
    "internal_border": "#6B5420",
    "internal_hover":  "#D97706",
    "internal_text":   "#10131C",
    # --- destructive controls ---
    "danger_hover":  "#3A1D22",
    "danger_border": "#5B2C33",
}

# Complaint status -> display color (used for badges, tree tags, dots)
STATUS_COLORS = {
    "SUBMITTED":           "#9AA4B5",
    "UNDER_REVIEW":        "#A78BFA",
    "IN_PROGRESS":         "#38BDF8",
    "WAITING_FOR_CUSTOMER": "#F59E0B",
    "RESOLVED":            "#22C55E",
    "REOPENED":            "#A78BFA",
    "CLOSED":              "#64748B",
    "REJECTED":            "#EF4444",
}

PRIORITY_COLORS = {
    "LOW":    "#9AA4B5",
    "MEDIUM": "#38BDF8",
    "HIGH":   "#F59E0B",
    "URGENT": "#EF4444",
}

ROLE_COLORS = {
    "ADMIN":   "#7167F8",
    "AGENT":   "#22C55E",
    "CUSTOMER": "#38BDF8",
}

# Statuses accepted by PATCH /api/complaints/{id}/status
STATUS_TARGETS = [
    "UNDER_REVIEW",
    "IN_PROGRESS",
    "WAITING_FOR_CUSTOMER",
    "REJECTED",
]

PRIORITIES = ["LOW", "MEDIUM", "HIGH", "URGENT"]

# Statuses where the complaint is still open work
# (mirrors src/models/Enums/status_groups.py ACTIVE_STATUSES - display
# hints only, the backend re-checks everything).
ACTIVE_STATUSES = {
    "SUBMITTED", "UNDER_REVIEW", "IN_PROGRESS",
    "WAITING_FOR_CUSTOMER", "REOPENED",
}

STATUS_CHANGABLE = ACTIVE_STATUSES  # where PATCH /status makes sense

# Fonts (Helvetica falls back gracefully on Linux)
FONT = {
    "logo":    ("Helvetica", 24, "bold"),
    "title":   ("Helvetica", 26, "bold"),
    "h1":      ("Helvetica", 22, "bold"),
    "h2":      ("Helvetica", 17, "bold"),
    "value":   ("Helvetica", 30, "bold"),
    "body":    ("Helvetica", 13),
    "bold":    ("Helvetica", 13, "bold"),
    "small":   ("Helvetica", 11),
    "button":  ("Helvetica", 14, "bold"),
}

