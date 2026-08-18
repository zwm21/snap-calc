"""Qt 控制器并发与降级行为。"""

import threading

from snap_calc.extract import calculate
from snap_calc.qt_ui.controller import Controller


def test_debounce_uses_latest_text(qtbot):
    calls = []

    def fake_calculate(text):
        calls.append(text)
        return calculate(text)

    controller = Controller(calculate_fn=fake_calculate, debounce_ms=10)
    with qtbot.waitSignal(controller.outcome_ready, timeout=1000):
        controller.input_changed("旧值 1+1")
        controller.input_changed("新值 2+2")

    assert calls == ["新值 2+2"]
    controller.shutdown()


def test_running_calculation_discards_stale_result_and_reruns(qtbot):
    started = threading.Event()
    release = threading.Event()
    calls = []
    outcomes = []

    def fake_calculate(text):
        calls.append(text)
        if len(calls) == 1:
            started.set()
            assert release.wait(2)
        return calculate(text)

    controller = Controller(calculate_fn=fake_calculate, debounce_ms=10)
    controller.outcome_ready.connect(outcomes.append)
    controller.submit_now("旧值 1+1")
    qtbot.waitUntil(started.is_set, timeout=1000)
    controller.submit_now("新值 2+2")
    release.set()
    qtbot.waitUntil(lambda: len(outcomes) == 1 and not controller.is_running, timeout=2000)

    assert calls == ["旧值 1+1", "新值 2+2"]
    assert outcomes[0].rows[0].value == 4
    controller.shutdown()


def test_large_preview_degrades_until_manual_submit(qtbot):
    calls = []
    controller = Controller(calculate_fn=lambda text: calls.append(text) or calculate(text))

    with qtbot.waitSignal(controller.status_changed) as signal:
        controller.input_changed("x" * 200_001)
    assert "实时预览已暂停" in signal.args[0]
    assert controller.preview_degraded is True
    assert calls == []

    with qtbot.waitSignal(controller.outcome_ready, timeout=2000):
        controller.submit_now("手动 3+4")
    assert calls == ["手动 3+4"]
    controller.shutdown()


def test_failure_recovers_busy_state(qtbot):
    def fail(_text):
        raise RuntimeError("boom")

    controller = Controller(calculate_fn=fail)
    failures = []
    busy = []
    controller.failed.connect(failures.append)
    controller.busy_changed.connect(busy.append)

    with qtbot.waitSignal(controller.failed, timeout=1000):
        controller.submit_now("1+1")
    qtbot.waitUntil(lambda: not controller.is_running)

    assert failures == ["RuntimeError('boom')"]
    assert busy == [True, False]
    controller.shutdown()


def test_empty_input_clears_without_starting_worker(qtbot):
    controller = Controller(calculate_fn=lambda _text: None)
    with qtbot.waitSignal(controller.cleared):
        controller.input_changed("   ")
    assert controller.is_running is False
    controller.shutdown()
