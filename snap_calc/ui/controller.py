"""计算编排：防抖实时预览、后台线程、结果代际与降级护栏。

线程通信约定：worker 只接触 queue，绝不直接调用 tkinter；
主线程以 root.after 轮询队列并应用结果，过期代际直接丢弃。
"""

import queue
import threading

from ..extract import calculate

_DEBOUNCE_MS = 300
_POLL_MS = 50
# 实时预览的输入规模护栏，超过则降级为仅手动计算
_PREVIEW_MAX_LINES = 5000
_PREVIEW_MAX_CHARS = 200_000


class Controller:
    def __init__(self, root, view):
        self.root = root
        self.view = view
        self._queue = queue.Queue()
        self._gen = 0
        self._running = False
        self._dirty = False
        self._debounce_id = None
        self._degraded = False
        self._poll()

    # ---------- 输入事件 ----------

    def on_input_changed(self):
        """输入区内容变化（<<Modified>>）后调用：安排防抖计算。"""
        if self._debounce_id is not None:
            self.root.after_cancel(self._debounce_id)
            self._debounce_id = None
        text = self.view.get_input()
        if len(text) > _PREVIEW_MAX_CHARS or text.count("\n") + 1 > _PREVIEW_MAX_LINES:
            if not self._degraded:
                self._degraded = True
                self.view.show_status(
                    "输入较大，实时预览已暂停，点击“开始”手动计算", sticky=True
                )
            return
        if self._degraded:
            self._degraded = False
            self.view.show_status("", sticky=True)
        if not text.strip():
            self.view.render_empty()
            return
        self._debounce_id = self.root.after(_DEBOUNCE_MS, self._submit)

    def submit_now(self):
        """手动触发（按钮/Ctrl+Enter/F5）：立即计算，不受防抖与降级限制。"""
        if self._debounce_id is not None:
            self.root.after_cancel(self._debounce_id)
            self._debounce_id = None
        if not self.view.get_input().strip():
            self.view.render_empty()
            return
        self.view.show_status("计算中…", sticky=True)
        self._start()

    # ---------- 计算管线 ----------

    def _submit(self):
        self._debounce_id = None
        self._start()

    def _start(self):
        if self._running:
            self._dirty = True  # 计算中又变了输入：完成后自动重算
            return
        self._running = True
        self._gen += 1
        gen = self._gen
        self.view.set_busy(True)
        snapshot = self.view.get_input()
        threading.Thread(target=self._worker, args=(gen, snapshot), daemon=True).start()

    def _worker(self, gen, text):
        try:
            outcome = calculate(text)
            self._queue.put(("done", gen, outcome))
        except Exception as exc:  # 兜底：任何异常都必须解除 busy 状态
            self._queue.put(("fail", gen, repr(exc)))

    def _poll(self):
        try:
            while True:
                self._handle(self._queue.get_nowait())
        except queue.Empty:
            pass
        self.root.after(_POLL_MS, self._poll)

    def _handle(self, msg):
        kind, gen = msg[0], msg[1]
        if gen != self._gen:
            return  # 过期代际：丢弃
        if kind == "done":
            self._running = False
            self.view.set_busy(False)
            self.view.render(msg[2])
        else:  # fail
            self._running = False
            self.view.set_busy(False)
            self.view.show_status(f"内部错误：{msg[2]}", sticky=True)
        if self._dirty:
            self._dirty = False
            self._start()
