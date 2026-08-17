"""计算结果的显示格式化（Decimal，精确）。"""

from decimal import Decimal, localcontext

# 格式化专用上下文精度：需覆盖“30 位整数 + 10 位小数”的取整窗口
_FMT_PREC = 60

# 常规显示窗口：调整后指数在 [-10, 30) 内直接精确展示，窗口外用科学计数法。
# 上界取 30 是为了让“万亿级乘积”这类精确大数仍完整显示，而非过早进科学计数。
_SCI_MIN_EXP = -10
_SCI_MAX_EXP = 30


def format_result(value, *, group=True):
    """Decimal → 结果显示字符串。

    - 0（含 -0）显示 "0"
    - |v| < 1e-10 或 ≥ 1e30 用科学计数法（如 1e-11、1.23456789e+45）
    - 其余精确展示：仅去除除法带来的长尾（保留到小数点后 10 位），可带千分位分组
    """
    if not isinstance(value, Decimal):
        value = Decimal(str(value))
    with localcontext() as ctx:
        ctx.prec = _FMT_PREC
        if value.is_zero():
            return "0"
        adjusted = value.adjusted()
        if adjusted < _SCI_MIN_EXP or adjusted >= _SCI_MAX_EXP:
            s = _scientific(value)
            return s
        d = round(value, 10)
        if d == d.to_integral_value():
            s = str(int(d))
        else:
            s = format(d, "f")
            if "." in s:
                s = s.rstrip("0").rstrip(".")
        if group:
            s = _add_thousands(s)
        return s


def _scientific(value):
    # 10 位有效数字的科学计数，去掉尾随零（1.000000000e+30 → 1e+30）
    s = f"{value:.9e}"
    mant, _, exp = s.partition("e")
    if "." in mant:
        mant = mant.rstrip("0").rstrip(".")
    return f"{mant}e{exp}"


def _add_thousands(s):
    if "e" in s or "E" in s:
        return s
    neg = s.startswith("-")
    if neg:
        s = s[1:]
    int_part, dot, frac = s.partition(".")
    grouped = f"{int(int_part):,}" if int_part else "0"
    return ("-" if neg else "") + grouped + (dot + frac if dot else "")
