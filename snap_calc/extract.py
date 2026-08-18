"""行级提取：从“文本+算式”混合行中提取行尾算式并计算，支持批量与合计。"""

import re
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum

from .engine import ARITHMETIC_ERRORS, EXPR_CHARS, FULLWIDTH_MAP, safe_eval
from .formatting import format_result

# 解析失败时向左回退重试的次数上限，防止病态长行拖慢计算
_MAX_SPLIT_RETRY = 50

_CHUNK_RE = re.compile(r"\S+")


class Status(Enum):
    OK = "ok"
    CALC_ERROR = "calc_error"
    PARSE_ERROR = "parse_error"


@dataclass(frozen=True)
class LineResult:
    """单行解析结果。status 为 OK 时 value 有效；source 是实际参与计算的算式。"""

    text: str
    source: str | None
    status: Status
    value: Decimal | None

    def display(self, *, group=True):
        """结果列的显示文本；group 控制千位符分组（展示层关注点）。"""
        if self.status is Status.OK:
            return format_result(self.value, group=group)
        if self.status is Status.CALC_ERROR:
            return "[计算错误]"
        return "[解析错误]"


@dataclass(frozen=True)
class Summary:
    valid: int
    total: int
    total_sum: Decimal


@dataclass(frozen=True)
class CalculationOutcome:
    rows: list[LineResult]
    summary: Summary


def parse_line(line):
    """解析单行，返回 LineResult；空白行返回 None。"""
    line = line.strip()
    if not line:
        return None
    # 1:1 字符映射，normalized 与 line 索引对齐
    normalized = line.translate(FULLWIDTH_MAP)

    # 从行尾向前找出连续的算式字符作为候选算式
    s = len(normalized)
    while s > 0 and normalized[s - 1] in EXPR_CHARS:
        s -= 1
    candidate = normalized[s:]

    # 先尝试最长候选；失败时只在空白边界向右回退重试（每次跳过一段非空白块），
    # 绝不在字符中间截断，避免静默算出“看起来正常”的错误结果
    chunk_starts = [m.start() for m in _CHUNK_RE.finditer(candidate)]
    for cs in chunk_starts[:_MAX_SPLIT_RETRY]:
        source = candidate[cs:]
        text = line[: s + cs].strip()
        try:
            return LineResult(text, source.strip(), Status.OK, safe_eval(source))
        except ARITHMETIC_ERRORS:
            return LineResult(text, source.strip(), Status.CALC_ERROR, None)
        except ValueError:
            continue
    return LineResult(line, None, Status.PARSE_ERROR, None)


def calculate(text):
    """批量计算多行文本，返回逐行结果与合计（仅统计 OK 行，Decimal 精确求和）。"""
    rows = []
    valid = 0
    total_sum = Decimal(0)
    for line in text.splitlines():
        result = parse_line(line)
        if result is None:
            continue
        rows.append(result)
        if result.status is Status.OK:
            valid += 1
            total_sum += result.value
    return CalculationOutcome(rows, Summary(valid, len(rows), total_sum))
