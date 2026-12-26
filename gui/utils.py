"""Small shared helpers."""


def format_date(value):
    """ISO timestamp -> 'YYYY-MM-DD HH:MM:SS' (or '-' when empty)."""
    if not value:
        return "—"
    return str(value)[:19].replace("T", " ")


def fit_dialog(dialog, master, width=520):
    """Resize a Toplevel to exactly fit its content and center it over
    `master`.

    Fixed dialog sizes clip the bottom rows (Submit/Cancel buttons)
    whenever fonts render larger than expected, so the height is taken
    from the requested size of the packed content instead.
    """
    dialog.update_idletasks()
    height = dialog.winfo_reqheight()
    width = max(width, dialog.winfo_reqwidth())
    x = master.winfo_rootx() + (master.winfo_width() - width) // 2
    y = master.winfo_rooty() + (master.winfo_height() - height) // 2
    dialog.geometry(f"{width}x{height}+{max(x, 0)}+{max(y, 0)}")
