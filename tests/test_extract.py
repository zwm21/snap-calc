"""行提取与批量计算测试（含 todo.md 既有案例与新增回归）。"""

from decimal import Decimal

import pytest

from snap_calc.extract import Status, calculate, parse_line


class TestParseLineOk:
    @pytest.mark.parametrize(
        "line,text,source,value",
        [
            ("1 + 2", "", "1 + 2", Decimal(3)),
            ("(1+2)*3", "", "(1+2)*3", Decimal(9)),
            ("温度-5+3", "温度", "-5+3", Decimal(-2)),
            ("１＋２", "", "1+2", Decimal(3)),
            ("总价1,000+2", "总价", "1,000+2", Decimal(1002)),
            ("共 3, 4+5", "共 3,", "4+5", Decimal(9)),  # 空白边界回退
            ("温度−5+3", "温度", "-5+3", Decimal(-2)),  # U+2212 回归
            ("1+2\u200b+3", "", "1+2 +3", Decimal(6)),  # 零宽空格回归
            ("备注+2*3", "备注", "+2*3", Decimal(6)),  # 已知取舍：行首一元正负号
        ],
    )
    def test_ok(self, line, text, source, value):
        r = parse_line(line)
        assert r.text == text
        assert r.source == source
        assert r.status is Status.OK
        assert r.value == value

    def test_huge_literal_no_longer_overflows(self):
        # 行为变更：float 时代为 [计算错误]，Decimal 下可精确计算
        r = parse_line("9" * 400 + "+1")
        assert r.status is Status.OK
        assert r.value > Decimal(10) ** 399


class TestParseLineError:
    @pytest.mark.parametrize(
        "line",
        ["iPhone 15", "1+", "(1+2*3", "备注(a)1+2", "hello", "单独数字 42"],
    )
    def test_parse_error(self, line):
        r = parse_line(line)
        assert r.status is Status.PARSE_ERROR
        assert r.source is None
        assert r.display() == "[解析错误]"

    def test_calc_error(self):
        r = parse_line("1/(1-1)")
        assert r.status is Status.CALC_ERROR
        assert r.display() == "[计算错误]"

    def test_blank(self):
        assert parse_line("") is None
        assert parse_line("   \t ") is None

    def test_deep_nesting_is_error_not_crash(self):
        # 回归：3000 层括号/负号曾触发未捕获的 RecursionError
        assert parse_line("(" * 3000 + "1+2" + ")" * 3000).status is Status.PARSE_ERROR
        assert parse_line("-" * 3000 + "5").status is Status.PARSE_ERROR


class TestCalculate:
    def test_summary(self):
        text = "a 1+2\nb 3*4\nc 1/0\niPhone 15\n\n纯文本"
        out = calculate(text)
        assert len(out.rows) == 5  # 空白行跳过
        assert out.summary.valid == 2
        assert out.summary.total == 5
        assert out.summary.total_sum == Decimal(15)

    def test_sum_is_exact(self):
        out = calculate("\n".join(f"第{i}行 0.1+0.2" for i in range(10)))
        assert out.summary.total_sum == Decimal("3.0")

    def test_displays(self):
        out = calculate("a 1000+500\nb 1+")
        assert [r.display() for r in out.rows] == ["1,500", "[解析错误]"]
        assert [r.display(group=False) for r in out.rows] == ["1500", "[解析错误]"]

    def test_empty(self):
        out = calculate("")
        assert out.rows == []
        assert out.summary.valid == 0
