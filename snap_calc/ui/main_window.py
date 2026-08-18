"""主窗口：视图构建与交互绑定；计算编排见 controller。"""

import re
import tkinter as tk
from tkinter import ttk

from ..extract import Status
from ..formatting import format_result
from . import theme
from .controller import Controller

_RENDER_BATCH = 1000
_RENDER_BATCH_MS = 10
_STATUS_FLASH_MS = 2000
_MIN_SIZE = (600, 430)
_DEFAULT_GEOMETRY = "760x580"
_GEOMETRY_RE = re.compile(r"^\d+x\d+-?\d+-?\d+$")

_COLUMNS = ("text", "expr", "result")
_ALIGNMENTS = ("left", "center", "right")
_ALIGNMENT_LABELS = {"left": "左对齐", "center": "居中", "right": "右对齐"}
_ANCHORS = {"left": tk.W, "center": tk.CENTER, "right": tk.E}


class _AutoHideScrollbar(ttk.Scrollbar):
    """仅在关联控件发生溢出时显示，避免空白滚动条占用工作区。"""

    def __init__(self, master, **kwargs):
        kwargs.setdefault("takefocus", False)
        super().__init__(master, **kwargs)
        self._visible = True
        self._pending_visible = True
        self._visibility_after_id = None

    def set(self, first, last):
        super().set(first, last)
        visible = float(first) > 0.0 or float(last) < 1.0
        if visible == self._pending_visible:
            return
        self._pending_visible = visible
        if self._visibility_after_id is None:
            self._visibility_after_id = self.after_idle(self._apply_visibility)

    def _apply_visibility(self):
        self._visibility_after_id = None
        visible = self._pending_visible
        if visible == self._visible:
            return
        self._visible = visible
        if visible:
            self.grid()
        else:
            self.grid_remove()


class MainWindow:
    """视图 + 状态持有；计算、线程与防抖全部委托给 Controller。"""

    def __init__(self, root, settings):
        self.root = root
        self.settings = settings
        self._status_after_id = None
        self._render_after_id = None
        self._pending_rows = []
        self._last_outcome = None
        self._summary_copy = ""
        self._data = {}
        # 显示选项（构建前建立，控件通过 variable 关联）
        self.align_var = tk.StringVar(value="center")
        self.group_var = tk.BooleanVar(value=False)
        self._build()
        self._restore_state()
        # Controller 依赖视图 API，必须在控件就绪后创建
        self.controller = Controller(root, self)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ---------- 视图构建 ----------

    def _build(self):
        self.root.title("快捷算式计算器")
        self.root.minsize(*_MIN_SIZE)
        self.root.geometry(_DEFAULT_GEOMETRY)
        self.style = ttk.Style(self.root)
        self.style.theme_use("clam")

        self.root.rowconfigure(0, weight=1)
        self.root.columnconfigure(0, weight=1)
        main = ttk.Frame(self.root, padding=(14, 12, 14, 10))
        main.grid(row=0, column=0, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(1, weight=1, minsize=80)
        main.rowconfigure(3, weight=4, minsize=110)

        ttk.Label(main, text="输入", style="Section.TLabel").grid(
            row=0, column=0, sticky="w", pady=(0, 5)
        )

        # 输入区保留 Text 的 undo、Modified 和双向滚动能力。
        input_frame = ttk.Frame(main, style="WorkSurface.TFrame")
        input_frame.grid(row=1, column=0, sticky="nsew", pady=(0, 12))
        input_frame.rowconfigure(0, weight=1)
        input_frame.columnconfigure(0, weight=1)
        self.input_text = tk.Text(
            input_frame,
            height=8,
            wrap=tk.NONE,
            font=theme.FONTS["mono"],
            undo=True,
            padx=9,
            pady=8,
            borderwidth=0,
            highlightthickness=1,
        )
        self.input_vsb = _AutoHideScrollbar(
            input_frame, orient=tk.VERTICAL, command=self.input_text.yview
        )
        self.input_hsb = _AutoHideScrollbar(
            input_frame, orient=tk.HORIZONTAL, command=self.input_text.xview
        )
        self.input_text.grid(row=0, column=0, sticky="nsew")
        self.input_vsb.grid(row=0, column=1, sticky="ns")
        self.input_hsb.grid(row=1, column=0, sticky="ew")
        self.input_text.configure(
            yscrollcommand=self.input_vsb.set, xscrollcommand=self.input_hsb.set
        )

        # 结果标题和低频显示选项保持同一行，避免再占用一整条工具栏。
        result_header = ttk.Frame(main, style="Toolbar.TFrame")
        result_header.grid(row=2, column=0, sticky="ew", pady=(0, 5))
        result_header.columnconfigure(0, weight=1)
        ttk.Label(result_header, text="结果", style="Section.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        options = ttk.Frame(result_header, style="Toolbar.TFrame")
        options.grid(row=0, column=1, sticky="e")
        self.options_bar = options
        ttk.Label(options, text="对齐", style="Muted.TLabel").grid(
            row=0, column=0, padx=(0, 5)
        )
        self.align_btn = ttk.Menubutton(
            options, text=_ALIGNMENT_LABELS[self.align_var.get()], style="Option.TMenubutton"
        )
        self.align_btn.grid(row=0, column=1, sticky="ew")
        self.align_menu = tk.Menu(self.align_btn, tearoff=0)
        for key in _ALIGNMENTS:
            self.align_menu.add_radiobutton(
                label=_ALIGNMENT_LABELS[key],
                value=key,
                variable=self.align_var,
                command=self._on_alignment_change,
            )
        self.align_btn.configure(menu=self.align_menu)

        self.group_btn = ttk.Checkbutton(
            options,
            text="千位符",
            style="Toggle.TCheckbutton",
            variable=self.group_var,
            command=self._on_group_change,
        )
        self.group_btn.grid(row=0, column=2, padx=(10, 0))

        # 结果表：文本内容 | 算式 | 计算结果
        tree_frame = ttk.Frame(main, style="WorkSurface.TFrame")
        tree_frame.grid(row=3, column=0, sticky="nsew")
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)
        self.tree = ttk.Treeview(
            tree_frame, columns=_COLUMNS, show="headings", selectmode="browse"
        )
        self.tree.heading("text", text="文本内容", anchor=tk.CENTER)
        self.tree.heading("expr", text="算式", anchor=tk.CENTER)
        self.tree.heading("result", text="计算结果", anchor=tk.CENTER)
        self.tree.column("text", width=280, minwidth=280, stretch=True, anchor=tk.CENTER)
        self.tree.column("expr", width=190, minwidth=190, stretch=True, anchor=tk.CENTER)
        self.tree.column("result", width=160, minwidth=160, stretch=False, anchor=tk.CENTER)
        self.tree_vsb = _AutoHideScrollbar(
            tree_frame, orient=tk.VERTICAL, command=self.tree.yview
        )
        self.tree_hsb = _AutoHideScrollbar(
            tree_frame, orient=tk.HORIZONTAL, command=self.tree.xview
        )
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree_vsb.grid(row=0, column=1, sticky="ns")
        self.tree_hsb.grid(row=1, column=0, sticky="ew")
        self.tree.configure(
            yscrollcommand=self.tree_vsb.set, xscrollcommand=self.tree_hsb.set
        )

        ttk.Separator(main).grid(row=4, column=0, sticky="ew", pady=(10, 0))

        # 状态、合计、按钮分为三行，保证底部按钮始终左对齐且不挤压合计。
        self.status_var = tk.StringVar()
        self.status_label = ttk.Label(
            main,
            textvariable=self.status_var,
            style="Status.TLabel",
            anchor=tk.W,
        )
        self.summary_var = tk.StringVar()
        self.summary_label = ttk.Label(
            main,
            textvariable=self.summary_var,
            style="Summary.TLabel",
            anchor=tk.E,
            cursor="hand2",
        )
        self.status_label.grid(row=5, column=0, sticky="ew", pady=(7, 0))
        self.summary_label.grid(row=6, column=0, sticky="ew", pady=(2, 0))
        self.summary_label.bind("<Button-1>", lambda _e: self.copy_summary())

        footer = ttk.Frame(main, style="Toolbar.TFrame")
        footer.grid(row=7, column=0, sticky="ew", pady=(7, 0))
        commands = ttk.Frame(footer, style="Toolbar.TFrame")
        commands.grid(row=0, column=0, sticky="w")
        self.calc_btn = ttk.Button(
            commands, text="开始计算", style="Accent.TButton", command=self.on_calc
        )
        self.calc_btn.grid(row=0, column=0, sticky="ew")
        self.clear_btn = ttk.Button(commands, text="清空", command=self.on_clear)
        self.clear_btn.grid(row=0, column=1, padx=(6, 0), sticky="ew")
        self.theme_btn = ttk.Button(commands, text="切换深色", command=self.on_toggle_theme)
        self.theme_btn.grid(row=0, column=2, padx=(18, 0), sticky="ew")

        # 右键菜单与快捷键
        self._menu = tk.Menu(self.root, tearoff=0)
        self._menu.add_command(label="复制结果", command=lambda: self.copy_selection(True))
        self._menu.add_command(label="复制整行", command=lambda: self.copy_selection(False))
        self._menu.add_separator()
        self._menu.add_command(label="复制全部结果", command=self.copy_all_results)

        self.input_text.bind("<<Modified>>", self._on_modified)
        self.input_text.bind("<Control-Return>", self._on_calc_key)
        self.root.bind("<F5>", lambda _e: self.on_calc())
        self.tree.bind("<Double-1>", self.on_double_click)
        self.tree.bind("<Control-c>", self.on_ctrl_c)
        self.tree.bind("<Button-3>", self.on_context_menu)
        self.input_text.focus_set()

    # ---------- Controller 所需的视图 API ----------

    def get_input(self) -> str:
        return self.input_text.get("1.0", "end-1c")

    def set_busy(self, busy):
        self.calc_btn.config(state=tk.DISABLED if busy else tk.NORMAL)

    def show_status(self, msg, sticky=False):
        """状态栏消息；非 sticky 消息 2 秒后自动清除。"""
        if self._status_after_id is not None:
            self.root.after_cancel(self._status_after_id)
            self._status_after_id = None
        self.status_var.set(msg)
        if msg and not sticky:
            self._status_after_id = self.root.after(
                _STATUS_FLASH_MS, self._clear_status
            )

    def render(self, outcome, flash=True):
        """渲染计算结果：缓存数据供显示选项切换时重渲染；大结果集分批插入。"""
        self._cancel_pending_render()
        self._last_outcome = outcome
        self.tree.delete(*self.tree.get_children())
        self._pending_rows = outcome.rows
        self._render_chunk(0)

        s = outcome.summary
        if s.valid:
            display = format_result(s.total_sum, group=self.group_var.get())
            self._summary_copy = display
            self.summary_var.set(f"有效 {s.valid}/{s.total} 行 · 合计 {display}")
        else:
            self._summary_copy = ""
            self.summary_var.set(f"{s.total} 行" if s.total else "")
        if flash:
            self.show_status(f"完成，共 {s.total} 行")

    def render_empty(self):
        self._cancel_pending_render()
        self._pending_rows = []
        self._last_outcome = None
        self.tree.delete(*self.tree.get_children())
        self._summary_copy = ""
        self.summary_var.set("")

    # ---------- 内部渲染 ----------

    def _render_chunk(self, start):
        self._render_after_id = None
        rows = self._pending_rows
        end = min(start + _RENDER_BATCH, len(rows))
        for i in range(start, end):
            r = rows[i]
            if r.status is Status.OK:
                tags = ("stripe",) if i % 2 else ()
            else:
                tags = ("error",) if i % 2 == 0 else ("error_stripe",)
            self.tree.insert(
                "", tk.END,
                values=(r.text, r.source or "", r.display(group=self.group_var.get())),
                tags=tags,
            )
        if end < len(rows):
            self._render_after_id = self.root.after(
                _RENDER_BATCH_MS, self._render_chunk, end
            )

    def _cancel_pending_render(self):
        if self._render_after_id is not None:
            self.root.after_cancel(self._render_after_id)
            self._render_after_id = None

    def _clear_status(self):
        self._status_after_id = None
        self.status_var.set("")

    # ---------- 事件处理 ----------

    def on_calc(self):
        self.controller.submit_now()

    def _on_calc_key(self, _event):
        self.controller.submit_now()
        return "break"

    def on_clear(self):
        self.input_text.delete("1.0", "end")  # <<Modified>> 会联动清空结果

    def _on_modified(self, _event):
        # <<Modified>> 是电平信号：必须复位标志，否则后续修改不再触发
        if self.input_text.edit_modified():
            self.input_text.edit_modified(False)
            self.controller.on_input_changed()

    def on_toggle_theme(self):
        self.theme_name = "dark" if self.theme_name == "light" else "light"
        self._apply_theme()

    def _on_alignment_change(self):
        # anchor 是列级元数据：O(1) 即时生效，不触碰任何行
        key = self.align_var.get()
        anchor = _ANCHORS.get(key, tk.CENTER)
        for col in _COLUMNS:
            self.tree.column(col, anchor=anchor)
            self.tree.heading(col, anchor=anchor)
        self.align_btn.configure(text=_ALIGNMENT_LABELS.get(key, _ALIGNMENT_LABELS["center"]))

    def _on_group_change(self):
        # 从缓存重渲染（含合计栏），不触发重算；无结果时仅记录状态
        if self._last_outcome is not None:
            self.render(self._last_outcome, flash=False)

    # ---------- 复制 ----------

    def _copy(self, text):
        if not text:
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.show_status(f"已复制: {text}")

    def on_double_click(self, event):
        if self.tree.identify_region(event.x, event.y) != "cell":
            return
        item = self.tree.identify_row(event.y)
        col = self.tree.identify_column(event.x)
        if not item or not col or col == "#0":
            return
        idx = int(col[1:]) - 1
        self._copy(self.tree.item(item, "values")[idx])

    def on_ctrl_c(self, _event):
        self.copy_selection(result_only=True)
        return "break"

    def copy_selection(self, result_only):
        sel = self.tree.selection()
        if not sel:
            return
        values = self.tree.item(sel[0], "values")
        self._copy(values[2] if result_only else "\t".join(values))

    def copy_all_results(self):
        results = [
            self.tree.item(item, "values")[2] for item in self.tree.get_children("")
        ]
        if results:
            self._copy("\n".join(results))

    def copy_summary(self):
        self._copy(self._summary_copy)

    def on_context_menu(self, event):
        item = self.tree.identify_row(event.y)
        if not item:
            return
        self.tree.selection_set(item)
        try:
            self._menu.tk_popup(event.x_root, event.y_root)
        finally:
            self._menu.grab_release()

    # ---------- 主题与状态持久化 ----------

    def _apply_theme(self):
        theme.apply(
            self.root, self.style, self.theme_name,
            widgets={
                "input": self.input_text,
                "tree": self.tree,
                "menus": (self._menu, self.align_menu),
            },
        )
        self.theme_btn.config(
            text="切换浅色" if self.theme_name == "dark" else "切换深色"
        )

    def _restore_state(self):
        self._data = self.settings.load()
        self.theme_name = (
            self._data["theme"]
            if self._data.get("theme") in theme.THEMES
            else "light"
        )
        self._apply_theme()
        alignment = self._data.get("alignment")
        self.align_var.set(alignment if alignment in _ALIGNMENTS else "center")
        group_digits = self._data.get("group_digits")
        self.group_var.set(group_digits if isinstance(group_digits, bool) else False)
        self._on_alignment_change()
        geo = self._data.get("geometry")
        if isinstance(geo, str) and _GEOMETRY_RE.match(geo):
            try:
                self.root.geometry(geo)
            except tk.TclError:
                pass
        self._clamp_geometry()

    def _clamp_geometry(self):
        # 显示器拔除后保存的坐标可能落在屏幕外：粗校验并回退默认位置
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x, y = self.root.winfo_x(), self.root.winfo_y()
        if x <= -sw or x >= sw or y <= -sh or y >= sh:
            self.root.geometry(_DEFAULT_GEOMETRY)

    def _on_close(self):
        data = dict(self._data)
        data["theme"] = self.theme_name
        data["geometry"] = self.root.geometry()
        data["alignment"] = self.align_var.get()
        data["group_digits"] = self.group_var.get()
        try:
            self.settings.save(data)
        except OSError:
            pass  # 设置保存失败不阻止退出
        self.root.destroy()
