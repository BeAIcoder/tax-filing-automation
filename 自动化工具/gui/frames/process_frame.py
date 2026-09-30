#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
处理页面
显示数据处理进度和实时日志
"""

import logging
import queue
import threading
from datetime import datetime
from pathlib import Path

import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk

from gui.styles import COLORS, FONTS, PADDING
from main import run_tax_workflow


class ProcessFrame(tk.Frame):
    """处理进度页面"""

    def __init__(self, parent, app):
        super().__init__(parent, bg=COLORS["bg_card"])
        self.app = app
        self.process_thread = None
        self.is_processing = False
        self.process_completed = False
        self.progress_var = tk.DoubleVar(value=0)
        self._ui_queue = queue.Queue()
        self._create_ui()
        self._setup_logging()

    def _create_ui(self):
        """创建界面"""
        title_label = tk.Label(
            self,
            text="数据处理",
            font=FONTS["title"],
            fg=COLORS["text_title"],
            bg=COLORS["bg_card"],
        )
        title_label.pack(pady=PADDING["large"])

        progress_frame = tk.LabelFrame(
            self,
            text="处理进度",
            font=FONTS["heading"],
            fg=COLORS["text_body"],
            bg=COLORS["bg_card"],
            padx=PADDING["large"],
            pady=PADDING["large"],
        )
        progress_frame.pack(fill=tk.X, padx=PADDING["large"], pady=PADDING["medium"])

        self.progress_bar = ttk.Progressbar(
            progress_frame,
            mode="determinate",
            maximum=100,
            variable=self.progress_var,
            length=600,
        )
        self.progress_bar.pack(fill=tk.X, pady=PADDING["medium"])

        self.step_label = tk.Label(
            progress_frame,
            text="准备就绪",
            font=FONTS["body"],
            fg=COLORS["text_body"],
            bg=COLORS["bg_card"],
        )
        self.step_label.pack(pady=PADDING["small"])

        log_frame = tk.LabelFrame(
            self,
            text="处理日志",
            font=FONTS["heading"],
            fg=COLORS["text_body"],
            bg=COLORS["bg_card"],
            padx=PADDING["large"],
            pady=PADDING["large"],
        )
        log_frame.pack(
            fill=tk.BOTH, expand=True, padx=PADDING["large"], pady=PADDING["medium"]
        )

        self.log_text = scrolledtext.ScrolledText(
            log_frame,
            font=FONTS["small"],
            wrap=tk.WORD,
            height=15,
            bg="#F8F9FA",
            fg=COLORS["text_body"],
            state="disabled",
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)

        self.log_text.tag_config("INFO", foreground="#2563EB")
        self.log_text.tag_config("WARNING", foreground="#F59E0B")
        self.log_text.tag_config("ERROR", foreground="#EF4444")
        self.log_text.tag_config("SUCCESS", foreground="#10B981")

        button_frame = tk.Frame(self, bg=COLORS["bg_card"])
        button_frame.pack(fill=tk.X, padx=PADDING["large"], pady=PADDING["large"])

        prev_btn = tk.Button(
            button_frame,
            text="上一步",
            font=FONTS["body"],
            bg=COLORS["bg_card"],
            fg=COLORS["text_body"],
            relief="solid",
            cursor="hand2",
            padx=15,
            pady=8,
            command=lambda: self.app._on_nav_click(self.app._show_config, "config"),
        )
        prev_btn.pack(side=tk.LEFT)

        self.action_btn = tk.Button(
            button_frame,
            text="开始处理",
            font=FONTS["heading"],
            bg=COLORS["success"],
            fg="white",
            relief="flat",
            cursor="hand2",
            padx=30,
            pady=10,
            command=self._toggle_process,
        )
        self.action_btn.pack(side=tk.RIGHT)

    def _setup_logging(self):
        """设置日志处理器"""

        class TextHandler(logging.Handler):
            def __init__(self, ui_queue):
                super().__init__()
                self.ui_queue = ui_queue
                self._ui_handler = True

            def emit(self, record):
                msg = self.format(record)
                timestamp = datetime.now().strftime("%H:%M:%S")
                formatted_msg = f"[{timestamp}] {msg}\n"
                self.ui_queue.put(("log", formatted_msg, record.levelname))

        self.logger = logging.getLogger("tax_processor")
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False

        for handler in list(self.logger.handlers):
            if getattr(handler, "_ui_handler", False):
                self.logger.removeHandler(handler)
                handler.close()

        text_handler = TextHandler(self._ui_queue)
        text_handler.setFormatter(logging.Formatter("%(levelname)s: %(message)s"))
        self.logger.addHandler(text_handler)

    def _toggle_process(self):
        """切换处理状态"""
        if self.is_processing:
            messagebox.showinfo("处理中", "当前任务正在执行，请等待完成。")
            return
        self._start_process()

    def _start_process(self):
        """开始处理"""
        input_file = self.app.data_manager.get("input_file")
        if not input_file:
            messagebox.showwarning("提示", "请先选择财务数据文件")
            return

        self.is_processing = True
        self.process_completed = False
        self.progress_var.set(0)
        self.step_label.config(text="正在准备处理...")
        self.action_btn.config(
            text="处理中...", bg=COLORS["primary"], state=tk.DISABLED
        )
        self.log_text.config(state="normal")
        self.log_text.delete("1.0", tk.END)
        self.log_text.config(state="disabled")
        self.app.update_status("正在处理数据...")
        self.logger.info("开始执行税务处理流程")

        self.process_thread = threading.Thread(target=self._run_process, daemon=True)
        self.process_thread.start()
        self.after(50, self._poll_ui_queue)

    def _normalize_template_file(self):
        """规范化模板路径"""
        template_file = self.app.data_manager.get("template_file")
        if not template_file or template_file == "使用默认模板":
            return None
        return template_file

    def _run_process(self):
        """运行真实处理流程"""
        try:
            result = run_tax_workflow(
                data_file=self.app.data_manager.get("input_file"),
                template_file=self._normalize_template_file(),
                output_dir=self.app.data_manager.get("output_dir"),
                company_type=self.app.data_manager.get("company_type"),
                region=self.app.data_manager.get("region"),
                tax_config_overrides=self.app.data_manager.get("tax_config"),
                progress_callback=self._handle_progress_update,
                workflow_logger=self.logger,
            )
            self._ui_queue.put(("success", result))
        except Exception as exc:
            self._ui_queue.put(("failure", str(exc)))

    def _handle_progress_update(self, message, percent):
        """接收主流程进度并更新界面"""
        self._ui_queue.put(("progress", percent, message))

    def _poll_ui_queue(self):
        """在主线程中处理工作线程回传的 UI 事件"""
        should_continue = self.is_processing or not self._ui_queue.empty()

        while True:
            try:
                event = self._ui_queue.get_nowait()
            except queue.Empty:
                break

            event_type = event[0]
            if event_type == "progress":
                _, percent, message = event
                self.update_progress(percent, message)
            elif event_type == "log":
                _, text, level = event
                self._append_log_text(text, level)
            elif event_type == "success":
                _, result = event
                self._apply_workflow_result(result)
                self.process_completed = True
                self._finish_success()
                should_continue = False
            elif event_type == "failure":
                _, error_message = event
                self._finish_failure(error_message)
                should_continue = False

        if should_continue:
            self.after(50, self._poll_ui_queue)

    def _apply_workflow_result(self, result):
        """将工作流结果写回统一数据管理器"""
        self.app.data_manager.set("financial_data", result["financial_data"])
        self.app.data_manager.set("tax_results", result["tax_results"])
        self.app.data_manager.set("tax_summary", result["summary"])
        self.app.data_manager.set("adjustment_results", result["adjustment_results"])
        self.app.data_manager.set("output_files", result["output_files"])
        self.app.data_manager.set("output_dir", str(Path(result["output_excel"]).parent))

    def _finish_success(self):
        """处理成功后的收尾"""
        self.is_processing = False
        self.progress_var.set(100)
        self.step_label.config(text="处理完成")
        self.action_btn.config(
            text="开始处理", bg=COLORS["success"], state=tk.NORMAL
        )
        self.logger.success("所有处理完成，结果已保存")
        self.app.update_status("处理完成，可查看结果")
        self.after(600, self._auto_navigate)

    def _finish_failure(self, error_message):
        """处理失败后的收尾"""
        self.is_processing = False
        self.process_completed = False
        self.step_label.config(text="处理失败")
        self.action_btn.config(
            text="开始处理", bg=COLORS["success"], state=tk.NORMAL
        )
        self.logger.error("处理失败：%s", error_message)
        self.app.update_status("处理失败")
        messagebox.showerror("处理失败", error_message)

    def _auto_navigate(self):
        """自动导航到结果页面"""
        if self.process_completed:
            self.app._on_nav_click(self.app._show_result, "result")

    def append_log(self, message, level="INFO"):
        """外部调用的日志添加方法"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted_msg = f"[{timestamp}] {message}\n"
        self._append_log_text(formatted_msg, level)

    def _append_log_text(self, formatted_msg, level):
        """在主线程中写入日志文本"""
        self.log_text.config(state="normal")
        self.log_text.insert("end", formatted_msg, level)
        self.log_text.see("end")
        self.log_text.config(state="disabled")

    def update_progress(self, percent, step_text):
        """更新进度"""
        self.progress_var.set(max(0, min(100, percent)))
        self.step_label.config(text=step_text)
        self.app.update_status(step_text)

    def refresh_theme(self):
        """刷新主题"""
        self.configure(bg=COLORS["bg_card"])
        for widget in self.winfo_children():
            self._update_widget_theme(widget)

    def _update_widget_theme(self, widget):
        """递归更新主题"""
        try:
            widget_bg = widget.cget("bg")
            if widget_bg in ["#F3F4F6", "#1F2937"]:
                widget.configure(bg=COLORS["bg_main"])
            elif widget_bg in ["#FFFFFF", "#374151"]:
                widget.configure(bg=COLORS["bg_card"])
        except Exception:
            pass

        try:
            for child in widget.winfo_children():
                self._update_widget_theme(child)
        except Exception:
            pass


logging.SUCCESS = 25
logging.addLevelName(logging.SUCCESS, "SUCCESS")


def success(self, message, *args, **kwargs):
    if self.isEnabledFor(logging.SUCCESS):
        self._log(logging.SUCCESS, message, args, **kwargs)


logging.Logger.success = success
