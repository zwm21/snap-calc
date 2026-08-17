"""引擎层测试：归一化、词法、解析与求值。"""

from decimal import Decimal

import pytest

from snap_calc.engine import (
    _MAX_DEPTH,
    ARITHMETIC_ERRORS,
    EXPR_CHARS,
    FULLWIDTH_MAP,
    safe_eval,
    tokenize,
)


class TestNormalize:
    def test_fullwidth(self):
        assert "１＋２".translate(FULLWIDTH_MAP) == "1+2"
        assert "３×４".translate(FULLWIDTH_MAP) == "3*4"
        assert "６÷２".translate(FULLWIDTH_MAP) == "6/2"
        assert "１，０００".translate(FULLWIDTH_MAP) == "1,000"
        assert "（１＋２）".translate(FULLWIDTH_MAP) == "(1+2)"

    def test_math_minus_and_invisible(self):
        # U+2212 数学减号、NBSP、零宽空格、BOM
        assert "−".translate(FULLWIDTH_MAP) == "-"
        assert "1\xa0+\u200b2\ufeff".translate(FULLWIDTH_MAP) == "1 + 2 "

    def test_map_keeps_length(self):
        # 归一化必须保持 1:1 长度，行提取依赖索引对齐
        s = "温度−５＋\xa0１"
        assert len(s.translate(FULLWIDTH_MAP)) == len(s)

    def test_expr_chars_cover_operators(self):
        for ch in "0123456789+-*/()., \t":
            assert ch in EXPR_CHARS


class TestTokenize:
    def test_plain(self):
        assert tokenize("1 + 2.5*(3)") == [
            Decimal(1),
            "+",
            Decimal("2.5"),
            "*",
            "(",
            Decimal(3),
            ")",
        ]

    def test_tokens_are_decimal_not_float(self):
        assert isinstance(tokenize("1")[0], Decimal)

    def test_thousands(self):
        assert tokenize("1,234,567.89") == [Decimal("1234567.89")]

    @pytest.mark.parametrize("bad", ["12,34", "1,23,456", "1..2", "5."])
    def test_bad_number(self, bad):
        with pytest.raises(ValueError):
            tokenize(bad)

    def test_bad_char(self):
        with pytest.raises(ValueError):
            tokenize("1+e")

    def test_leading_dot(self):
        assert tokenize(".5") == [Decimal("0.5")]


class TestSafeEval:
    @pytest.mark.parametrize(
        "expr,expected",
        [
            ("1+2", Decimal(3)),
            ("1 + 2", Decimal(3)),
            ("1+2*3", Decimal(7)),
            ("(1+2)*3", Decimal(9)),
            ("8/4/2", Decimal(1)),
            ("10-3-2", Decimal(5)),
            ("--5+3", Decimal(8)),
            (".5*4", Decimal(2)),
            ("1,000+2", Decimal(1002)),
            ("10/4", Decimal("2.5")),
        ],
    )
    def test_ok(self, expr, expected):
        assert safe_eval(expr) == expected

    def test_decimal_exact(self):
        # float 时代的三类顽疾在 Decimal 引擎下的精确结果
        assert safe_eval("0.1+0.2") == Decimal("0.3")
        assert safe_eval("999999999999*999999999999") == Decimal("999999999998000000000001")
        assert safe_eval("0.5-0.54") == Decimal("-0.04")

    def test_parse_errors(self):
        for bad in ["1+", "(1+2", "()", "5", "", "1 2"]:
            with pytest.raises(ValueError):
                safe_eval(bad)

    def test_division_by_zero(self):
        with pytest.raises(ARITHMETIC_ERRORS):
            safe_eval("1/0")

    def test_depth_limit(self):
        ok = "(" * (_MAX_DEPTH - 5) + "1+2" + ")" * (_MAX_DEPTH - 5)
        assert safe_eval(ok) == Decimal(3)
        deep = "(" * (_MAX_DEPTH + 50) + "1+2" + ")" * (_MAX_DEPTH + 50)
        with pytest.raises(ValueError):
            safe_eval(deep)
        unary_deep = "-" * (_MAX_DEPTH + 50) + "5+1"
        with pytest.raises(ValueError):
            safe_eval(unary_deep)
