"""Button factories with the shared dark-theme styling.

Defaults are merged via dicts so callers can override any option
(for example text_color) without a duplicate-kwarg TypeError.
"""

import customtkinter as ctk

from theme import COLORS, FONT


def _make(params, master, text, command, width, height, kwargs):
    params.update(kwargs)
    return ctk.CTkButton(master, text=text, command=command, **params)


def primary_button(master, text, command=None, width=160, height=42,
                   **kwargs):
    """Filled accent button - the main call to action."""
    params = dict(
        width=width, height=height, corner_radius=10,
        fg_color=COLORS["primary"],
        hover_color=COLORS["primary_hover"],
        text_color=COLORS["on_primary"],
        font=FONT["button"],
    )
    return _make(params, master, text, command, width, height, kwargs)


def ghost_button(master, text, command=None, width=140, height=42,
                 **kwargs):
    """Outlined transparent button - secondary actions."""
    params = dict(
        width=width, height=height, corner_radius=10,
        fg_color="transparent",
        hover_color=COLORS["hover"],
        border_width=1,
        border_color=COLORS["border"],
        text_color=COLORS["text"],
        font=FONT["body"],
    )
    return _make(params, master, text, command, width, height, kwargs)


def danger_button(master, text, command=None, width=140, height=42,
                  **kwargs):
    """Red outlined button - destructive / logout actions."""
    params = dict(
        width=width, height=height, corner_radius=10,
        fg_color="transparent",
        hover_color=COLORS["danger_hover"],
        border_width=1,
        border_color=COLORS["error"],
        text_color=COLORS["error"],
        font=FONT["body"],
    )
    return _make(params, master, text, command, width, height, kwargs)


def small_button(master, text, command=None, width=90, height=30,
                 **kwargs):
    """Compact button for toolbars and tables."""
    params = dict(
        width=width, height=height, corner_radius=8,
        fg_color=COLORS["primary"],
        hover_color=COLORS["primary_hover"],
        text_color=COLORS["on_primary"],
        font=FONT["small"],
    )
    return _make(params, master, text, command, width, height, kwargs)
