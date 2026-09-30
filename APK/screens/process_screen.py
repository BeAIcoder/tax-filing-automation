import logging
import queue
import threading
import os

from kivy.uix.screenmanager import Screen
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.progressbar import ProgressBar
from kivy.uix.scrollview import ScrollView
from kivy.metrics import dp, sp
from kivy.clock import Clock
from kivy.logger import Logger
from kivy.utils import platform


def get_font_name():
    if platform == 'android':
        font_path = '/system/fonts/DroidSansFallback.ttf'
    elif platform == 'win':
        font_path = os.path.join(os.environ.get('WINDIR', 'C:\\Windows'), 'Fonts', 'msyh.ttc')
    else:
        font_path = None
    if font_path and os.path.exists(font_path):
        return font_path
    return None


FONT_NAME = get_font_name()


logging.SUCCESS = 25
logging.addLevelName(logging.SUCCESS, "SUCCESS")


class ProcessScreen(Screen):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._ui_queue = queue.Queue()
        self.is_processing = False
        self.process_completed = False
        self._build_ui()

    def _build_ui(self):
        root = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))

        header = Label(
            text="数据处理",
            font_size=sp(20),
            bold=True,
            color=(0.149, 0.388, 0.922, 1),
            size_hint_y=0.08,
            font_name=FONT_NAME,
        )
        root.add_widget(header)

        progress_box = BoxLayout(orientation="vertical", spacing=dp(6), size_hint_y=0.12)
        self.step_label = Label(
            text="准备就绪",
            font_size=sp(14),
            halign="left",
            valign="middle",
            color=(0.216, 0.259, 0.318, 1),
            size_hint_y=0.4,
            font_name=FONT_NAME,
        )
        progress_box.add_widget(self.step_label)

        self.progress_bar = ProgressBar(max=100, value=0, size_hint_y=0.6)
        progress_box.add_widget(self.progress_bar)
        root.add_widget(progress_box)

        log_header = Label(
            text="处理日志",
            font_size=sp(14),
            bold=True,
            halign="left",
            valign="middle",
            size_hint_y=0.06,
            color=(0.216, 0.259, 0.318, 1),
            font_name=FONT_NAME,
        )
        root.add_widget(log_header)

        scroll = ScrollView(size_hint_y=0.6)
        self.log_label = Label(
            text="",
            font_size=sp(12),
            halign="left",
            valign="top",
            text_size=(None, None),
            size_hint_y=None,
            color=(0.216, 0.259, 0.318, 1),
            font_name=FONT_NAME,
        )
        self.log_label.bind(
            width=lambda *a: self.log_label.setter("text_size")(self.log_label, (self.log_label.width, None)),
            texture_size=lambda *a: self.log_label.setter("height")(self.log_label, self.log_label.texture_size[1]),
        )
        scroll.add_widget(self.log_label)
        root.add_widget(scroll)

        btn_bar = BoxLayout(
            orientation="horizontal",
            spacing=dp(12),
            size_hint_y=0.1,
            padding=(0, dp(8)),
        )
        prev_btn = Button(
            text="上一步",
            font_size=sp(14),
            background_color=(0.82, 0.835, 0.859, 1),
            color=(0.216, 0.259, 0.318, 1),
            font_name=FONT_NAME,
        )
        prev_btn.bind(on_release=lambda x: self._go("config"))
        btn_bar.add_widget(prev_btn)

        self.action_btn = Button(
            text="开始处理",
            font_size=sp(16),
            background_color=(0.067, 0.725, 0.506, 1),
            color=(1, 1, 1, 1),
            font_name=FONT_NAME,
        )
        self.action_btn.bind(on_release=self._toggle_process)
        btn_bar.add_widget(self.action_btn)
        root.add_widget(btn_bar)

        self.add_widget(root)
        self._log_lines = []

    def _toggle_process(self, instance):
        if self.is_processing:
            return
        self._start_process()

    def _start_process(self):
        from workflow import run_tax_workflow

        input_file = self.manager.get_data("input_file")
        if not input_file:
            self._append_log("[ERROR] 请先选择财务数据文件")
            return

        self.is_processing = True
        self.process_completed = False
        self.progress_bar.value = 0
        self.step_label.text = "正在准备处理..."
        self.action_btn.text = "处理中..."
        self.action_btn.disabled = True
        self._log_lines = []
        self.log_label.text = ""

        template_file = self.manager.get_data("template_file")
        output_dir = self.manager.get_data("output_dir")
        company_type = self.manager.get_data("company_type")
        region = self.manager.get_data("region")
        tax_config = self.manager.get_data("tax_config")

        workflow_logger = logging.getLogger("tax_processor_kivy")
        workflow_logger.setLevel(logging.INFO)
        handler = _QueueHandler(self._ui_queue)
        handler.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
        workflow_logger.handlers = [handler]

        def worker():
            try:
                result = run_tax_workflow(
                    data_file=input_file,
                    template_file=template_file if template_file else None,
                    output_dir=output_dir,
                    company_type=company_type,
                    region=region,
                    tax_config_overrides=tax_config,
                    progress_callback=self._handle_progress,
                    workflow_logger=workflow_logger,
                )
                self._ui_queue.put(("success", result))
            except Exception as exc:
                import traceback
                error_detail = traceback.format_exc()
                workflow_logger.error("处理异常: %s\n%s", exc, error_detail)
                self._ui_queue.put(("failure", str(exc)))

        threading.Thread(target=worker, daemon=True).start()
        Clock.schedule_interval(self._poll_queue, 0.1)

    def _handle_progress(self, message, percent):
        self._ui_queue.put(("progress", percent, message))

    def _poll_queue(self, dt):
        while True:
            try:
                event = self._ui_queue.get_nowait()
            except queue.Empty:
                break

            etype = event[0]
            if etype == "progress":
                _, percent, message = event
                self.progress_bar.value = max(0, min(100, percent))
                self.step_label.text = message
            elif etype == "log":
                _, text = event
                self._append_log(text)
            elif etype == "success":
                _, result = event
                self._apply_result(result)
                self._finish_success()
                Clock.unschedule(self._poll_queue)
                return
            elif etype == "failure":
                _, error_msg = event
                self._finish_failure(error_msg)
                Clock.unschedule(self._poll_queue)
                return

    def _append_log(self, text):
        self._log_lines.append(text.rstrip())
        display = "\n".join(self._log_lines[-200:])
        self.log_label.text = display

    def _apply_result(self, result):
        self.manager.set_data("financial_data", result["financial_data"])
        self.manager.set_data("tax_results", result["tax_results"])
        self.manager.set_data("tax_summary", result["summary"])
        self.manager.set_data("adjustment_results", result["adjustment_results"])
        self.manager.set_data("output_files", result["output_files"])
        from pathlib import Path
        self.manager.set_data("output_dir", str(Path(result["output_excel"]).parent))

    def _finish_success(self):
        self.is_processing = False
        self.process_completed = True
        self.progress_bar.value = 100
        self.step_label.text = "处理完成"
        self.action_btn.text = "开始处理"
        self.action_btn.disabled = False
        Clock.schedule_once(lambda dt: setattr(self.manager, "current", "result"), 1.0)

    def _finish_failure(self, error_msg):
        self.is_processing = False
        self.process_completed = False
        self.step_label.text = "处理失败"
        self.action_btn.text = "开始处理"
        self.action_btn.disabled = False
        self._append_log(f"\n[ERROR] {error_msg}")

    def _go(self, screen_name):
        self.manager.current = screen_name


class _QueueHandler(logging.Handler):
    def __init__(self, ui_queue):
        super().__init__()
        self.ui_queue = ui_queue

    def emit(self, record):
        from datetime import datetime
        ts = datetime.now().strftime("%H:%M:%S")
        msg = self.format(record)
        self.ui_queue.put(("log", f"[{ts}] {msg}\n"))
