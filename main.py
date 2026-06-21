import re
import tkinter as tk
from tkinter import ttk


def tokenize(expr):
    tokens = []
    i = 0
    while i < len(expr):
        ch = expr[i]
        if ch.isspace():
            i += 1
            continue
        if ch in "+-*/":
            tokens.append(ch)
            i += 1
        elif ch.isdigit() or ch == ".":
            j = i
            while j < len(expr) and (expr[j].isdigit() or expr[j] == "."):
                j += 1
            tokens.append(float(expr[i:j]))
            i = j
        else:
            raise ValueError(f"非法字符: {ch}")
            i += 1
    return tokens


def safe_eval(expr_str):
    tokens = tokenize(expr_str)
    if not tokens:
        raise ValueError("空表达式")

    processed = []
    i = 0
    while i < len(tokens):
        token = tokens[i]
        if token == "*":
            processed[-1] = processed[-1] * tokens[i + 1]
            i += 2
        elif token == "/":
            if tokens[i + 1] == 0:
                raise ZeroDivisionError("除零错误")
            processed[-1] = processed[-1] / tokens[i + 1]
            i += 2
        else:
            processed.append(token)
            i += 1

    result = processed[0]
    for k in range(1, len(processed), 2):
        op = processed[k]
        val = processed[k + 1]
        if op == "+":
            result += val
        elif op == "-":
            result -= val

    return result


def format_result(value):
    if abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    return f"{round(value, 1):.1f}"


EXPR_PATTERN = re.compile(r"^(.*?)(\d+(?:\.\d+)?(?:[+\-*/]\d+(?:\.\d+)?)*)$")


def parse_line(line):
    line = line.strip()
    if not line:
        return None, None
    m = EXPR_PATTERN.match(line)
    if not m:
        return line, "[解析错误]"
    text = m.group(1).strip()
    expr = m.group(2)
    try:
        val = safe_eval(expr)
        return text, format_result(val)
    except ZeroDivisionError:
        return text, "[计算错误]"
    except Exception:
        return text, "[解析错误]"


class App:
    def __init__(self, root):
        root.title("快捷算式计算器")
        root.geometry("640x500")
        root.minsize(400, 300)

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
        self.tree.delete(*self.tree.get_children())
        raw = self.input_text.get("1.0", "end-1c")
        lines = raw.splitlines()
        for line in lines:
            text, result = parse_line(line)
            if text is None and result is None:
                continue
            self.tree.insert("", tk.END, values=(text, result))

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
        self.status_var.set(msg)
        self.tree.after(2000, lambda: self.status_var.set(""))


if __name__ == "__main__":
    root = tk.Tk()
    App(root)
    root.mainloop()
