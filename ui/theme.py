"""Светлая тема интерфейса: цвета, шрифты и ttk-стили.

Расчётное ядро не зависит от этого модуля. Стили применяются один раз
на корневом окне и наследуются всеми Toplevel.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk


# --- Палитра -----------------------------------------------------------------

BG = "#F3F5F8"
SURFACE = "#FFFFFF"
SURFACE_MUTED = "#E8EDF3"
CHIP = "#EEF2F6"
BORDER = "#D5DDE6"
BORDER_STRONG = "#C2CDD8"

TEXT = "#1B2838"
TEXT_MUTED = "#5E6E80"
TEXT_FAINT = "#7B8B9C"

ACCENT = "#1D4E89"
ACCENT_HOVER = "#163E6D"
ACCENT_SOFT = "#E6EEF7"
ACCENT_TEXT = "#FFFFFF"

SUCCESS = "#1F6B4A"
WARNING = "#B45309"
TEAL = "#0F6B66"
ORANGE = "#C2410C"
PURPLE = "#5B3A9E"

# Графики — тот же светлый язык, чтобы окно результатов выглядело цельным.
PLOT_FACE = "#FFFFFF"
PLOT_AXES = "#FAFBFD"
PLOT_GRID = "#E4EAF1"
PLOT_SPINE = "#C5D0DB"
PLOT_COLORS = (
    "#1D4E89",
    "#C2410C",
    "#0F6B66",
    "#7C3AED",
    "#B45309",
    "#BE185D",
    "#365314",
    "#334155",
)

FONT_FAMILY = "Segoe UI"
FONT_UI = (FONT_FAMILY, 10)
FONT_UI_SMALL = (FONT_FAMILY, 9)
FONT_TITLE = (FONT_FAMILY, 18, "bold")
FONT_SUBTITLE = (FONT_FAMILY, 10)
FONT_SECTION = (FONT_FAMILY, 11, "bold")
FONT_METRIC = (FONT_FAMILY, 16, "bold")
FONT_METRIC_LABEL = (FONT_FAMILY, 8)
FONT_BUTTON = (FONT_FAMILY, 10, "bold")


def show_maximized(window: tk.Misc) -> None:
    """Развернуть окно на рабочую область, не включая полноэкранный режим.

    Состояние zoomed оставляет заголовок и кнопку закрытия. Размер из geometry()
    остаётся тем, к которому окно возвращается после восстановления.
    """
    def apply() -> None:
        try:
            if window.winfo_exists():
                window.state("zoomed")
        except tk.TclError:
            return

    try:
        window.state("zoomed")
    except tk.TclError:
        pass
    try:
        window.after(0, apply)
    except tk.TclError:
        return


def apply_theme(root: tk.Misc) -> ttk.Style:
    """Один раз настроить ttk и фон окна; дочерние окна наследуют эти стили."""
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    root.configure(bg=BG)
    try:
        root.option_add("*Font", FONT_UI)
        root.option_add("*TearOff", False)
    except tk.TclError:
        pass

    style.configure(".", background=BG, foreground=TEXT, font=FONT_UI)

    style.configure("TFrame", background=BG)
    style.configure("Card.TFrame", background=SURFACE)
    style.configure("Toolbar.TFrame", background=SURFACE)
    style.configure("Status.TFrame", background=SURFACE_MUTED)

    style.configure("TLabel", background=BG, foreground=TEXT, font=FONT_UI)
    style.configure("Card.TLabel", background=SURFACE, foreground=TEXT)
    style.configure("AppTitle.TLabel", background=BG, foreground=TEXT, font=FONT_TITLE)
    style.configure("AppSubtitle.TLabel", background=BG, foreground=TEXT_MUTED, font=FONT_SUBTITLE)
    style.configure("SectionIntro.TLabel", background=BG, foreground=TEXT_MUTED, font=FONT_UI)
    style.configure("Field.TLabel", background=BG, foreground=TEXT, font=FONT_UI)
    style.configure("Hint.TLabel", background=CHIP, foreground=TEXT_MUTED, font=FONT_UI_SMALL)
    style.configure("Muted.TLabel", background=BG, foreground=TEXT_MUTED, font=FONT_UI)
    style.configure("Status.TLabel", background=SURFACE_MUTED, foreground=TEXT_MUTED, font=FONT_UI_SMALL)
    style.configure("HelpTitle.TLabel", background=BG, foreground=TEXT, font=(FONT_FAMILY, 16, "bold"))
    style.configure("HelpContext.TLabel", background=ACCENT_SOFT, foreground=ACCENT)

    style.configure(
        "TButton",
        background=SURFACE,
        foreground=TEXT,
        font=FONT_UI,
        padding=(12, 6),
        borderwidth=1,
        relief="solid",
    )
    style.map(
        "TButton",
        background=[("active", SURFACE_MUTED), ("pressed", CHIP), ("disabled", SURFACE_MUTED)],
        foreground=[("disabled", TEXT_FAINT)],
        bordercolor=[("!disabled", BORDER), ("disabled", BORDER)],
    )

    style.configure(
        "Primary.TButton",
        background=ACCENT,
        foreground=ACCENT_TEXT,
        font=FONT_BUTTON,
        padding=(16, 8),
        borderwidth=0,
        relief="flat",
    )
    style.map(
        "Primary.TButton",
        background=[("active", ACCENT_HOVER), ("pressed", ACCENT_HOVER), ("disabled", BORDER_STRONG)],
        foreground=[("disabled", SURFACE)],
    )

    style.configure(
        "Ghost.TButton",
        background=BG,
        foreground=ACCENT,
        font=FONT_UI,
        padding=(10, 6),
        borderwidth=0,
        relief="flat",
    )
    style.map(
        "Ghost.TButton",
        background=[("active", ACCENT_SOFT), ("pressed", CHIP)],
        foreground=[("active", ACCENT_HOVER)],
    )

    style.configure(
        "Help.TButton",
        background=SURFACE,
        foreground=ACCENT,
        font=(FONT_FAMILY, 9, "bold"),
        padding=(4, 1),
        borderwidth=1,
        relief="raised",
        width=2,
    )
    style.map(
        "Help.TButton",
        background=[("active", ACCENT_SOFT), ("pressed", CHIP)],
        foreground=[("active", ACCENT_HOVER)],
        bordercolor=[("!disabled", BORDER)],
    )

    style.configure(
        "TEntry",
        fieldbackground=SURFACE,
        background=SURFACE,
        foreground=TEXT,
        insertcolor=TEXT,
        padding=5,
        bordercolor=BORDER,
        lightcolor=BORDER,
        darkcolor=BORDER,
    )
    style.map(
        "TEntry",
        fieldbackground=[("readonly", CHIP), ("disabled", SURFACE_MUTED)],
        foreground=[("disabled", TEXT_FAINT)],
        bordercolor=[("focus", ACCENT), ("!focus", BORDER)],
        lightcolor=[("focus", ACCENT), ("!focus", BORDER)],
        darkcolor=[("focus", ACCENT), ("!focus", BORDER)],
    )

    style.configure(
        "TCombobox",
        fieldbackground=SURFACE,
        background=SURFACE,
        foreground=TEXT,
        padding=4,
        bordercolor=BORDER,
        arrowcolor=TEXT_MUTED,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", SURFACE), ("disabled", SURFACE_MUTED)],
        foreground=[("disabled", TEXT_FAINT)],
        bordercolor=[("focus", ACCENT), ("!focus", BORDER)],
        arrowcolor=[("disabled", TEXT_FAINT)],
    )

    style.configure(
        "TCheckbutton",
        background=BG,
        foreground=TEXT,
        font=FONT_UI,
        padding=(2, 2),
    )
    style.map(
        "TCheckbutton",
        background=[("active", BG)],
        foreground=[("disabled", TEXT_FAINT)],
        indicatorcolor=[("selected", ACCENT), ("!selected", SURFACE)],
    )
    style.configure("Toolbar.TLabel", background=SURFACE, foreground=TEXT_MUTED, font=FONT_UI)
    style.configure(
        "Toolbar.TCheckbutton",
        background=SURFACE,
        foreground=TEXT,
        font=FONT_UI,
        padding=(2, 2),
    )
    style.map(
        "Toolbar.TCheckbutton",
        background=[("active", SURFACE)],
        indicatorcolor=[("selected", ACCENT), ("!selected", SURFACE)],
    )

    style.configure(
        "TRadiobutton",
        background=BG,
        foreground=TEXT,
        font=FONT_UI,
        padding=(2, 1),
    )
    style.map(
        "TRadiobutton",
        background=[("active", BG)],
        indicatorcolor=[("selected", ACCENT), ("!selected", SURFACE)],
    )

    style.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 6, 0, 0))
    style.configure(
        "TNotebook.Tab",
        background=SURFACE_MUTED,
        foreground=TEXT_MUTED,
        font=FONT_UI,
        padding=(14, 8),
        borderwidth=0,
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", SURFACE), ("active", CHIP)],
        foreground=[("selected", ACCENT), ("active", TEXT)],
        lightcolor=[("selected", SURFACE)],
        expand=[("selected", [1, 1, 1, 0])],
    )

    style.configure(
        "Treeview",
        background=SURFACE,
        fieldbackground=SURFACE,
        foreground=TEXT,
        font=FONT_UI,
        rowheight=26,
        bordercolor=BORDER,
        lightcolor=BORDER,
        darkcolor=BORDER,
    )
    style.configure(
        "Treeview.Heading",
        background=SURFACE_MUTED,
        foreground=TEXT,
        font=(FONT_FAMILY, 9, "bold"),
        relief="flat",
        padding=(6, 6),
        bordercolor=BORDER,
    )
    style.map(
        "Treeview",
        background=[("selected", ACCENT_SOFT)],
        foreground=[("selected", ACCENT)],
    )
    style.map(
        "Treeview.Heading",
        background=[("active", CHIP)],
        relief=[("active", "flat")],
    )

    style.configure(
        "Vertical.TScrollbar",
        background=SURFACE_MUTED,
        troughcolor=BG,
        bordercolor=BG,
        arrowcolor=TEXT_MUTED,
        relief="flat",
    )
    style.configure(
        "Horizontal.TScrollbar",
        background=SURFACE_MUTED,
        troughcolor=BG,
        bordercolor=BG,
        arrowcolor=TEXT_MUTED,
        relief="flat",
    )

    style.configure("TSeparator", background=BORDER)
    style.configure("TPanedwindow", background=BG)
    style.configure(
        "TLabelframe",
        background=BG,
        foreground=TEXT,
        bordercolor=BORDER,
        relief="solid",
    )
    style.configure("TLabelframe.Label", background=BG, foreground=TEXT_MUTED, font=FONT_UI_SMALL)

    return style
