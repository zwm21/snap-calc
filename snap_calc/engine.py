"""表达式引擎：归一化、词法分析、递归下降解析与求值。

纯函数模块，不依赖 tkinter，可独立单元测试。数值运算使用 Decimal 精确算术。
"""

import re
from decimal import Decimal, DivisionByZero, InvalidOperation, Overflow, localcontext

# 运算精度：50 位有效数字，足以精确容纳日常金额与位数级别的加减乘
_ENGINE_PREC = 50

# 括号/一元符号的最大嵌套深度：超限按解析错误处理，避免深嵌套触发 RecursionError
_MAX_DEPTH = 200

_DIGITS = "0123456789"
_OPERATOR_CHARS = "+-*/()"
_NUMBER_CHARS = _DIGITS + ".,"

# 数字格式：普通数字，或带千分位逗号（逗号后必须恰好 3 位），可带小数部分
_NUMBER_RE = re.compile(r"^(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?$|^\.\d+$", re.ASCII)

# 全角字符归一化：全角数字/运算符/括号/小数点/逗号/空格，以及 × ÷。
# 必须保持 1:1 映射：normalized 与原行索引对齐，extract 依赖该性质切分文本列。
FULLWIDTH_MAP = str.maketrans(
    "０１２３４５６７８９＋－＊／（）．，×÷　",
    "0123456789+-*/().,*/ ",
)
# 附加易混淆/不可见字符（同样 1:1）
FULLWIDTH_MAP[ord("−")] = "-"  # U+2212 数学减号（Word/网页复制常见）
FULLWIDTH_MAP[0x00A0] = " "  # 不换行空格
FULLWIDTH_MAP[0x200B] = " "  # 零宽空格（网页复制常见）
FULLWIDTH_MAP[0xFEFF] = " "  # BOM / 零宽不换行空格

# 可能属于算式的字符（归一化之后）：由 tokenizer 接受的字符派生，单一真源
EXPR_CHARS = frozenset(_DIGITS + "., \t" + _OPERATOR_CHARS)

# 计算类错误（除零、溢出、非法算术）：上层归类为“计算错误”
ARITHMETIC_ERRORS = (DivisionByZero, InvalidOperation, Overflow)


def tokenize(expr):
    """把归一化后的算式切成 token 列表：操作符为 str，操作数为 Decimal。

    数字分组非法或出现不支持字符时抛 ValueError。
    """
    tokens = []
    i = 0
    n = len(expr)
    while i < n:
        ch = expr[i]
        if ch.isspace():
            i += 1
        elif ch in _OPERATOR_CHARS:
            tokens.append(ch)
            i += 1
        elif ch in _NUMBER_CHARS:
            j = i
            while j < n and expr[j] in _NUMBER_CHARS:
                j += 1
            raw = expr[i:j]
            if not _NUMBER_RE.match(raw):
                raise ValueError(f"非法数字: {raw}")
            tokens.append(Decimal(raw.replace(",", "")))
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
        self._depth = 0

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
            value = value * rhs if op == "*" else value / rhs
        return value

    def _factor(self):
        self._depth += 1
        if self._depth > _MAX_DEPTH:
            raise ValueError("括号或符号嵌套过深")
        try:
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
            if isinstance(tok, Decimal):
                return self._next()
            raise ValueError("表达式不完整")
        finally:
            self._depth -= 1


def safe_eval(expr_str):
    """求值算式字符串，返回 Decimal。

    非法输入抛 ValueError（解析错误）；除零/溢出等抛 decimal 异常（计算错误，
    见 ARITHMETIC_ERRORS）。
    """
    tokens = tokenize(expr_str)
    if not tokens:
        raise ValueError("空表达式")
    try:
        with localcontext() as ctx:
            ctx.prec = _ENGINE_PREC
            parser = _Parser(tokens)
            value = parser.parse()
    except RecursionError:  # 深度上限之外的兜底
        raise ValueError("括号或符号嵌套过深") from None
    if not parser.has_binary_op:
        # 单独一个数字（如行尾恰好是型号数字）不视为算式
        raise ValueError("不是算式")
    if not value.is_finite():
        raise OverflowError("计算溢出")
    return value
