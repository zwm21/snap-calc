import math
import re
import threading
import tkinter as tk
from tkinter import ttk

# 全角字符归一化：全角数字/运算符/括号/小数点/逗号/空格，以及 × ÷
_FULLWIDTH_MAP = str.maketrans(
    "０１２３４５６７８９＋－＊／（）．，×÷　",
    "0123456789+-*/().,*/ ",
)

_DIGITS = "0123456789"

# 数字格式：普通数字，或带千分位逗号（逗号后必须恰好 3 位），可带小数部分
_NUMBER_RE = re.compile(r"^(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?$|^\.\d+$", re.ASCII)

# 可能属于算式的字符（归一化之后）
_EXPR_CHARS = set(_DIGITS + "+-*/()., \t")

# 解析失败时向左回退重试的次数上限，防止病态长行拖慢计算
_MAX_SPLIT_RETRY = 50


def tokenize(expr):
    tokens = []
    i = 0
    n = len(expr)
    while i < n:
        ch = expr[i]
        if ch.isspace():
            i += 1
        elif ch in "+-*/()":
            tokens.append(ch)
            i += 1
        elif ch in _DIGITS or ch in ".,":
            j = i
            while j < n and (expr[j] in _DIGITS or expr[j] in ".,"):
                j += 1
            raw = expr[i:j]
            if not _NUMBER_RE.match(raw):
                raise ValueError(f"非法数字: {raw}")
            tokens.append(float(raw.replace(",", "")))
            i = j
        else:
            raise ValueError(f"非法字符: {ch}")
    return tokens


class _Parser:
    """递归下降解析器：expr := term (('+'|'-') term)*
    term := factor (('*'|'/') factor)*
    factor := ('+'|'-') factor | number | '(' expr ')'
    """

    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.has_binary_op = False

    def _peek(self):
        return self.tokens[self.pos] if self.pos < len(self.tokens) else None

    def _next(self):
        tok = self._peek()
        self.pos += 1
        return tok

    def parse(self):
        value = self._expr()
        if self.pos != len(self.tokens):
            raise ValueError("表达式不完整")
        return value

    def _expr(self):
        value = self._term()
        while self._peek() in ("+", "-"):
            op = self._next()
            self.has_binary_op = True
            rhs = self._term()
            value = value + rhs if op == "+" else value - rhs
        return value

    def _term(self):
        value = self._factor()
        while self._peek() in ("*", "/"):
            op = self._next()
            self.has_binary_op = True
            rhs = self._factor()
            if op == "*":
                value = value * rhs
            else:
                if rhs == 0:
                    raise ZeroDivisionError("除零错误")
                value = value / rhs
        return value

    def _factor(self):
        tok = self._peek()
        if tok == "+":
            self._next()
            return self._factor()
        if tok == "-":
            self._next()
            return -self._factor()
        if tok == "(":
            self._next()
            value = self._expr()
            if self._next() != ")":
                raise ValueError("括号不匹配")
            return value
        if isinstance(tok, float):
            return self._next()
        raise ValueError("表达式不完整")


def safe_eval(expr_str):
    tokens = tokenize(expr_str)
    if not tokens:
        raise ValueError("空表达式")
    parser = _Parser(tokens)
    value = parser.parse()
    if not parser.has_binary_op:
        # 单独一个数字（如行尾恰好是型号数字）不视为算式
        raise ValueError("不是算式")
    if not math.isfinite(value):
        raise OverflowError("计算溢出")
    return value


def format_result(value):
    # 只用于清理浮点运算噪声（如 0.1+0.2），不做展示性舍入
    rounded = round(value, 10)
    if rounded == 0:
        return "0"
    if rounded == int(rounded):
        return str(int(rounded))
    return str(rounded)


def parse_line(line):
    line = line.strip()
    if not line:
        return None, None
    # 1:1 字符映射，normalized 与 line 索引对齐
    normalized = line.translate(_FULLWIDTH_MAP)

    # 从行尾向前找出连续的算式字符作为候选算式
    s = len(normalized)
    while s > 0 and normalized[s - 1] in _EXPR_CHARS:
        s -= 1
    candidate = normalized[s:]

    # 先尝试最长候选；解析失败时只在空白边界向右回退重试，
    # 绝不在字符中间截断，避免静默算出"看起来正常"的错误结果
    start = 0
    for _ in range(_MAX_SPLIT_RETRY):
        sub = candidate[start:].strip()
        if not sub:
            break
        text = line[: s + start].strip()
        try:
            return text, format_result(safe_eval(sub))
        except (ZeroDivisionError, OverflowError):
            return text, "[计算错误]"
        except ValueError:
            pass
        lead = len(candidate[start:]) - len(candidate[start:].lstrip())
        chunk_start = start + lead
        m = re.search(r"\s", candidate[chunk_start:])
        if not m:
            break
        start = chunk_start + m.start()
    return line, "[解析错误]"


class App:
    def __init__(self, root):
        root.title("快捷算式计算器")
        root.geometry("640x500")
        root.minsize(400, 300)

        self._status_after_id = None
        self._calc_running = False

        main_frame = ttk.Frame(root, padding=8)
        main_frame.pack(fill=tk.BOTH, expand=True)

        input_label = ttk.Label(main_frame, text="输入样例（每行：描述文本+算式）")
        input_label.pack(anchor=tk.W)

        self.input_text = tk.Text(main_frame, height=8, wrap=tk.NONE,
                                  font=("Consolas", 10))
        self.input_text.pack(fill=tk.BOTH, expand=False, pady=(2, 6))

        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=(0, 6))
        self.calc_btn = ttk.Button(btn_frame, text="开始", command=self.on_calc)
        self.calc_btn.pack(side=tk.LEFT)

        self.status_var = tk.StringVar()
        self.status_bar = ttk.Label(main_frame, textvariable=self.status_var,
                                    relief=tk.SUNKEN, anchor=tk.W, padding=(4, 2))
        self.status_bar.pack(fill=tk.X, side=tk.BOTTOM)

        tree_frame = ttk.Frame(main_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True)

        columns = ("text", "result")
        self.tree = ttk.Treeview(tree_frame, columns=columns, show="headings",
                                 selectmode="browse")
        self.tree.heading("text", text="文本内容")
        self.tree.heading("result", text="计算结果")
        self.tree.column("text", width=300, stretch=True)
        self.tree.column("result", width=120, stretch=True, anchor=tk.CENTER)

        vsb = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        tree_frame.rowconfigure(0, weight=1)
        tree_frame.columnconfigure(0, weight=1)

        self.tree.bind("<Double-1>", self.on_double_click)

    def on_calc(self):
        if self._calc_running:
            return
        self._calc_running = True
        self.calc_btn.config(state=tk.DISABLED)
        self.status_var.set("计算中...")
        raw = self.input_text.get("1.0", "end-1c")
        threading.Thread(target=self._calc_worker, args=(raw,),
                         daemon=True).start()

    def _calc_worker(self, raw):
        rows = []
        for line in raw.splitlines():
            text, result = parse_line(line)
            if text is None and result is None:
                continue
            rows.append((text, result))
        self.tree.after(0, self._show_results, rows)

    def _show_results(self, rows):
        self.tree.delete(*self.tree.get_children())
        for text, result in rows:
            self.tree.insert("", tk.END, values=(text, result))
        self.calc_btn.config(state=tk.NORMAL)
        self._calc_running = False
        self.flash_status(f"完成，共 {len(rows)} 行")

    def on_double_click(self, event):
        region = self.tree.identify_region(event.x, event.y)
        if region != "cell":
            return
        col = self.tree.identify_column(event.x)
        item = self.tree.identify_row(event.y)
        if not item:
            return
        col_idx = int(col[1:]) - 1
        value = self.tree.item(item, "values")[col_idx]
        self.tree.clipboard_clear()
        self.tree.clipboard_append(str(value))
        self.flash_status(f"已复制: {value}")

    def flash_status(self, msg):
        if self._status_after_id is not None:
            self.tree.after_cancel(self._status_after_id)
        self.status_var.set(msg)
        self._status_after_id = self.tree.after(2000, self._clear_status)

    def _clear_status(self):
        self._status_after_id = None
        self.status_var.set("")


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
