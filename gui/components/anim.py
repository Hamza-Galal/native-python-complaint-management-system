"""Lightweight, honest widget animations (no fake effects)."""

__all__ = ["count_up"]


def count_up(label, target, steps=14, delay=42):
    """Animate an integer onto `label`, ending exactly at `target`.

    Non-integer values are set directly. Safe against widget teardown:
    ticks stop silently when the label is destroyed, and a previous
    animation on the same label is cancelled first.
    """
    try:
        if isinstance(target, bool):
            raise ValueError
        target_int = int(target)
    except (TypeError, ValueError):
        try:
            label.configure(text=str(target))
        except Exception:
            pass
        return

    prev = getattr(label, "_count_up_after", None)
    if prev is not None:
        try:
            label.after_cancel(prev)
        except Exception:
            pass

    if target_int == 0:
        try:
            label.configure(text="0")
        except Exception:
            pass
        return

    state = {"i": 0}

    def tick():
        try:
            if not label.winfo_exists():
                return
        except Exception:
            return
        state["i"] += 1
        try:
            if state["i"] >= steps:
                label.configure(text=str(target_int))
                return
            label.configure(
                text=str(round(target_int * state["i"] / steps)))
            label._count_up_after = label.after(delay, tick)
        except Exception:
            return

    try:
        label._count_up_after = label.after(0, tick)
    except Exception:
        pass
