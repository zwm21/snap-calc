"""Qt 计算编排：防抖、串行后台任务与主线程信号回送。"""

from collections.abc import Callable

from PySide6.QtCore import QObject, QRunnable, QThreadPool, QTimer, Signal, Slot

from ..extract import CalculationOutcome, calculate

_DEBOUNCE_MS = 300
_PREVIEW_MAX_LINES = 5000
_PREVIEW_MAX_CHARS = 200_000


class _WorkerSignals(QObject):
    completed = Signal(int, object)
    failed = Signal(int, str)


class _CalculationWorker(QRunnable):
    def __init__(self, generation: int, text: str, calculate_fn: Callable[[str], object]):
        super().__init__()
        self.generation = generation
        self.text = text
        self.calculate_fn = calculate_fn
        self.signals = _WorkerSignals()

    @Slot()
    def run(self) -> None:
        try:
            outcome = self.calculate_fn(self.text)
        except Exception as exc:
            self.signals.failed.emit(self.generation, repr(exc))
        else:
            self.signals.completed.emit(self.generation, outcome)


class Controller(QObject):
    """窗口无关的计算状态机，所有公开方法都应由 GUI 线程调用。"""

    busy_changed = Signal(bool)
    status_changed = Signal(str, bool)
    outcome_ready = Signal(object)
    cleared = Signal()
    failed = Signal(str)

    def __init__(
        self,
        parent=None,
        *,
        calculate_fn: Callable[[str], CalculationOutcome] = calculate,
        debounce_ms: int = _DEBOUNCE_MS,
    ):
        super().__init__(parent)
        self._calculate_fn = calculate_fn
        self._debounce_ms = debounce_ms
        self._pool = QThreadPool()
        self._pool.setMaxThreadCount(1)
        self._pool.setExpiryTimeout(-1)
        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.timeout.connect(self._submit_debounced)

        self._latest_text = ""
        self._generation = 0
        self._active_generation: int | None = None
        self._active_worker: _CalculationWorker | None = None
        self._running = False
        self._dirty = False
        self._active_obsolete = False
        self._degraded = False
        self._shutting_down = False

    @property
    def is_running(self) -> bool:
        return self._running

    @property
    def preview_degraded(self) -> bool:
        return self._degraded

    def input_changed(self, text: str) -> None:
        if self._shutting_down:
            return
        self._debounce.stop()
        self._latest_text = text
        if self._running:
            self._active_obsolete = True

        if not text.strip():
            self._dirty = False
            self._degraded = False
            self.cleared.emit()
            return

        if len(text) > _PREVIEW_MAX_CHARS or text.count("\n") + 1 > _PREVIEW_MAX_LINES:
            self._dirty = False
            if not self._degraded:
                self._degraded = True
                self.status_changed.emit("输入较大，实时预览已暂停，点击“开始计算”手动计算", True)
            return

        if self._degraded:
            self._degraded = False
            self.status_changed.emit("", True)
        self._debounce.start(self._debounce_ms)

    def submit_now(self, text: str) -> None:
        if self._shutting_down:
            return
        self._debounce.stop()
        self._latest_text = text
        if not text.strip():
            if self._running:
                self._active_obsolete = True
            self._dirty = False
            self.cleared.emit()
            return
        self._degraded = False
        self.status_changed.emit("计算中…", True)
        self._start()

    def shutdown(self, wait_ms: int = 200) -> None:
        if self._shutting_down:
            return
        self._shutting_down = True
        self._debounce.stop()
        self._dirty = False
        self._active_obsolete = True
        self._pool.clear()
        self._pool.waitForDone(wait_ms)

    @Slot()
    def _submit_debounced(self) -> None:
        self._start()

    def _start(self) -> None:
        if self._shutting_down:
            return
        if self._running:
            self._dirty = True
            self._active_obsolete = True
            return

        self._running = True
        self._dirty = False
        self._active_obsolete = False
        self._generation += 1
        generation = self._generation
        self._active_generation = generation
        worker = _CalculationWorker(generation, self._latest_text, self._calculate_fn)
        worker.signals.completed.connect(self._handle_completed)
        worker.signals.failed.connect(self._handle_failed)
        self._active_worker = worker
        self.busy_changed.emit(True)
        self._pool.start(worker)

    @Slot(int, object)
    def _handle_completed(self, generation: int, outcome: object) -> None:
        if generation != self._active_generation:
            return
        obsolete = self._active_obsolete
        self._finish_active()
        if not self._shutting_down and not obsolete:
            self.outcome_ready.emit(outcome)
        self._continue_or_idle()

    @Slot(int, str)
    def _handle_failed(self, generation: int, message: str) -> None:
        if generation != self._active_generation:
            return
        obsolete = self._active_obsolete
        self._finish_active()
        if not self._shutting_down and not obsolete:
            self.failed.emit(message)
            self.status_changed.emit(f"内部错误：{message}", True)
        self._continue_or_idle()

    def _finish_active(self) -> None:
        self._running = False
        self._active_worker = None
        self._active_generation = None

    def _continue_or_idle(self) -> None:
        if self._shutting_down:
            return
        if self._dirty and self._latest_text.strip():
            self._start()
            return
        self._dirty = False
        self.busy_changed.emit(False)
