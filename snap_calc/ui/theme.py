"""主题：浅/深调色板与 ttk.Style 配置（基于 clam，可整处微调）。"""

from ..font_config import FONT_FAMILY, FONT_SIZE

FONTS = {
    "ui": (FONT_FAMILY, FONT_SIZE),
    "ui_bold": (FONT_FAMILY, FONT_SIZE, "bold"),
    "mono": (FONT_FAMILY, FONT_SIZE),
}

LIGHT = {
    "bg": "#f4f6f3",
    "surface": "#ffffff",
    "surface_alt": "#e9eeea",
    "border": "#d7dfd9",
    "fg": "#27332d",
    "muted": "#66766d",
    "accent": "#527564",
    "accent_fg": "#ffffff",
    "accent_hover": "#456454",
    "error": "#b65f62",
    "stripe": "#f5f8f5",
    "input_bg": "#fcfdfc",
    "tree_field": "#ffffff",
    "heading_bg": "#eaf0ec",
    "selected": "#d9e9e0",
    "focus": "#6c9a84",
    "error_surface": "#fbefee",
}

DARK = {
    "bg": "#1e2521",
    "surface": "#27312b",
    "surface_alt": "#303b34",
    "border": "#465249",
    "fg": "#e6eee8",
    "muted": "#a5b3aa",
    "accent": "#8ab49d",
    "accent_fg": "#1c2921",
    "accent_hover": "#9bc3ac",
    "error": "#f29a98",
    "stripe": "#2b352f",
    "input_bg": "#1b211e",
    "tree_field": "#232c26",
    "heading_bg": "#303b34",
    "selected": "#3c5b4a",
    "focus": "#9bc8ae",
    "error_surface": "#472e30",
}

THEMES = {"light": LIGHT, "dark": DARK}


def apply(root, style, name, widgets):
    """应用主题到全局样式与需要手动配色的 non-ttk 控件（Text 等）。

    widgets: {"input": Text, "tree": Treeview, "menus": tuple[Menu, ...]}。
    """
    p = THEMES[name]

    style.configure(
        ".",
        background=p["bg"],
        foreground=p["fg"],
        bordercolor=p["border"],
        font=FONTS["ui"],
    )
    style.configure("TFrame", background=p["bg"])
    style.configure("Toolbar.TFrame", background=p["bg"])
    style.configure("WorkSurface.TFrame", background=p["surface_alt"], relief="flat")
    style.configure("TLabel", background=p["bg"], foreground=p["fg"])
    style.configure(
        "Section.TLabel",
        background=p["bg"],
        foreground=p["fg"],
        font=FONTS["ui_bold"],
    )
    style.configure("Muted.TLabel", background=p["bg"], foreground=p["muted"])
    style.configure(
        "Status.TLabel",
        background=p["bg"],
        foreground=p["muted"],
        padding=(0, 2),
    )
    style.configure(
        "Summary.TLabel",
        background=p["bg"],
        foreground=p["accent"],
        padding=(0, 2),
        font=FONTS["ui_bold"],
    )
    style.configure(
        "TButton",
        background=p["surface"],
        foreground=p["fg"],
        bordercolor=p["border"],
        lightcolor=p["surface"],
        darkcolor=p["border"],
        padding=(11, 5),
    )
    style.map(
        "TButton",
        background=[
            ("disabled", p["bg"]),
            ("pressed", p["surface_alt"]),
            ("active", p["surface_alt"]),
        ],
        foreground=[("disabled", p["muted"])],
    )
    style.configure(
        "Accent.TButton",
        background=p["accent"],
        foreground=p["accent_fg"],
        bordercolor=p["accent"],
        lightcolor=p["accent"],
        darkcolor=p["accent"],
        padding=(15, 5),
    )
    style.map(
        "Accent.TButton",
        background=[
            ("disabled", p["border"]),
            ("pressed", p["accent_hover"]),
            ("active", p["accent_hover"]),
        ],
        foreground=[("disabled", p["muted"])],
    )
    style.configure(
        "Option.TMenubutton",
        background=p["surface"],
        foreground=p["fg"],
        bordercolor=p["border"],
        lightcolor=p["surface"],
        darkcolor=p["border"],
        padding=(9, 4),
        width=7,
    )
    style.map(
        "Option.TMenubutton",
        background=[
            ("pressed", p["surface_alt"]),
            ("active", p["surface_alt"]),
        ],
        foreground=[("disabled", p["muted"])],
    )

    # 复用按钮布局移除 clam 的叉形 Checkbutton indicator，保留复选语义和键盘操作。
    style.layout("Toggle.TCheckbutton", style.layout("TButton"))
    style.configure(
        "Toggle.TCheckbutton",
        background=p["surface"],
        foreground=p["fg"],
        bordercolor=p["border"],
        lightcolor=p["surface"],
        darkcolor=p["border"],
        padding=(10, 4),
        anchor="center",
        width=6,
    )
    style.map(
        "Toggle.TCheckbutton",
        background=[
            ("selected", p["selected"]),
            ("pressed", p["surface_alt"]),
            ("active", p["surface_alt"]),
        ],
        foreground=[
            ("disabled", p["muted"]),
            ("selected", p["accent"]),
        ],
        bordercolor=[("selected", p["accent"])],
    )
    style.configure(
        "Treeview",
        background=p["tree_field"],
        foreground=p["fg"],
        fieldbackground=p["tree_field"],
        rowheight=29,
        bordercolor=p["border"],
        font=FONTS["mono"],
    )
    style.map(
        "Treeview",
        background=[("selected", p["selected"])],
        foreground=[("selected", p["fg"])],
    )
    style.configure(
        "Treeview.Heading",
        background=p["heading_bg"],
        foreground=p["fg"],
        font=FONTS["ui_bold"],
        relief="flat",
        padding=(8, 6),
    )
    style.configure(
        "TScrollbar",
        background=p["surface"],
        troughcolor=p["bg"],
        bordercolor=p["border"],
        lightcolor=p["surface"],
        darkcolor=p["border"],
        arrowcolor=p["muted"],
    )
    style.configure("TSeparator", background=p["border"])

    root.config(background=p["bg"])

    text = widgets["input"]
    text.config(
        background=p["input_bg"],
        foreground=p["fg"],
        insertbackground=p["fg"],
        selectbackground=p["selected"],
        selectforeground=p["fg"],
        highlightbackground=p["border"],
        highlightcolor=p["focus"],
    )

    tree = widgets["tree"]
    tree.tag_configure("stripe", background=p["stripe"])
    tree.tag_configure("error", background=p["error_surface"], foreground=p["error"])
    tree.tag_configure(
        "error_stripe", background=p["error_surface"], foreground=p["error"]
    )

    for menu in widgets.get("menus", ()):
        menu.configure(
            background=p["surface"],
            foreground=p["fg"],
            font=FONTS["ui"],
            activebackground=p["selected"],
            activeforeground=p["fg"],
            selectcolor=p["accent"],
            borderwidth=1,
            relief="flat",
        )
