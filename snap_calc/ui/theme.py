"""主题：浅/深调色板与 ttk.Style 配置（基于 clam，可整处微调）。"""

FONTS = {
    "ui": ("Microsoft YaHei UI", 9),
    "ui_bold": ("Microsoft YaHei UI", 9, "bold"),
    "mono": ("Consolas", 11),
}

LIGHT = {
    "bg": "#f4f5f7",
    "surface": "#ffffff",
    "border": "#d8dce2",
    "fg": "#24292f",
    "muted": "#6e7681",
    "accent": "#1f6feb",
    "accent_fg": "#ffffff",
    "accent_hover": "#1a5fd0",
    "error": "#cf222e",
    "stripe": "#f0f2f5",
    "input_bg": "#ffffff",
    "tree_field": "#ffffff",
    "heading_bg": "#eaeef2",
    "selected": "#cfe3ff",
    "indicator": "#c8ced6",
}

DARK = {
    "bg": "#16181d",
    "surface": "#1f232b",
    "border": "#3a4150",
    "fg": "#e2e5ea",
    "muted": "#98a0ab",
    "accent": "#4493f8",
    "accent_fg": "#ffffff",
    "accent_hover": "#3b82f6",
    "error": "#f47067",
    "stripe": "#1b1f26",
    "input_bg": "#14171c",
    "tree_field": "#1b1f26",
    "heading_bg": "#262b34",
    "selected": "#24406e",
    "indicator": "#4a5261",
}

THEMES = {"light": LIGHT, "dark": DARK}


def apply(root, style, name, widgets):
    """应用主题到全局样式与需要手动配色的 non-ttk 控件（Text 等）。

    widgets: {"input": Text, "tree": Treeview}；状态/合计栏经由专属 ttk 样式配置。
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
    style.configure("TLabel", background=p["bg"], foreground=p["fg"])
    style.configure(
        "Status.TLabel",
        background=p["surface"],
        foreground=p["muted"],
        padding=(6, 3),
    )
    style.configure(
        "Summary.TLabel",
        background=p["surface"],
        foreground=p["accent"],
        padding=(6, 3),
        font=FONTS["ui_bold"],
    )
    style.configure(
        "TButton",
        background=p["surface"],
        foreground=p["fg"],
        bordercolor=p["border"],
        lightcolor=p["surface"],
        darkcolor=p["border"],
        padding=(10, 3),
    )
    style.map(
        "TButton",
        background=[("disabled", p["bg"]), ("active", p["stripe"])],
        foreground=[("disabled", p["muted"])],
    )
    style.configure(
        "Accent.TButton",
        background=p["accent"],
        foreground=p["accent_fg"],
        bordercolor=p["accent"],
        lightcolor=p["accent"],
        darkcolor=p["accent"],
        padding=(14, 3),
    )
    style.map(
        "Accent.TButton",
        background=[("disabled", p["border"]), ("active", p["accent_hover"])],
        foreground=[("disabled", p["muted"])],
    )
    style.configure(
        "Treeview",
        background=p["tree_field"],
        foreground=p["fg"],
        fieldbackground=p["tree_field"],
        rowheight=26,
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
        padding=(6, 4),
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
    for name in ("TRadiobutton", "TCheckbutton"):
        style.configure(
            name,
            background=p["bg"],
            foreground=p["fg"],
            indicatorbackground=p["indicator"],
        )
        style.map(
            name,
            background=[("active", p["surface"])],
            indicatorbackground=[("selected", p["accent"]), ("pressed", p["border"])],
        )

    root.config(background=p["bg"])

    text = widgets["input"]
    text.config(
        background=p["input_bg"],
        foreground=p["fg"],
        insertbackground=p["fg"],
        selectbackground=p["selected"],
        selectforeground=p["fg"],
        highlightbackground=p["border"],
        highlightcolor=p["accent"],
    )

    tree = widgets["tree"]
    tree.tag_configure("stripe", background=p["stripe"])
    tree.tag_configure("error", foreground=p["error"])
    tree.tag_configure("error_stripe", background=p["stripe"], foreground=p["error"])
