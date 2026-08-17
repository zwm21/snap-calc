"""结果格式化测试。"""

from decimal import Decimal

import pytest

from snap_calc.formatting import format_result


@pytest.mark.parametrize(
    "value,expected",
    [
        (Decimal(0), "0"),
        (Decimal("-0.0"), "0"),
        (Decimal(3), "3"),
        (Decimal(-2), "-2"),
        (Decimal("0.3"), "0.3"),
        (Decimal("-0.04"), "-0.04"),
        (Decimal("2.222"), "2.222"),
        (Decimal("2.50"), "2.5"),  # 剥尾随零
        (Decimal("0.0000000001"), "0.0000000001"),  # 1e-10 仍在常规窗口
        (Decimal("1E-11"), "1e-11"),  # 窗口外科学计数，不再吞成 0
        (Decimal("4E-11"), "4e-11"),
        (Decimal("1234567.89"), "1,234,567.89"),
        (Decimal(1000), "1,000"),
        (Decimal(-12345678), "-12,345,678"),
        (Decimal("999999999998000000000001"), "999,999,999,998,000,000,000,001"),
        (Decimal("1E+30"), "1e+30"),
        (Decimal("1.23456789012E+45"), "1.23456789e+45"),
    ],
)
def test_default_grouped(value, expected):
    assert format_result(value) == expected


@pytest.mark.parametrize(
    "value,expected",
    [
        (Decimal("1234567.89"), "1234567.89"),
        (Decimal(1000), "1000"),
        (Decimal("-12345678.9"), "-12345678.9"),
    ],
)
def test_no_group(value, expected):
    assert format_result(value, group=False) == expected


def test_division_noise_trimmed():
    assert format_result(Decimal(1) / Decimal(3), group=False) == "0.3333333333"


def test_large_value_round_no_invalid_operation():
    # 回归：默认精度下 round(大数, 10) 会抛 InvalidOperation，格式化须在高精度上下文中进行
    # （用字符串构造避免测试自身受默认 28 位上下文影响）
    v = Decimal("999999999999999999999999.12345678901")
    assert format_result(v) == "999,999,999,999,999,999,999,999.123456789"
