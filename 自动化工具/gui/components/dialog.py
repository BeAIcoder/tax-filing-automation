#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
对话框组件
统一风格的对话框实现
"""

import tkinter as tk
from tkinter import ttk
from typing import Optional, Callable

from gui.styles import COLORS, FONTS, PADDING


class BaseDialog(tk.Toplevel):
    """对话框基类"""

    def __init__(self, parent, title: str = "", modal: bool = True, **kwargs):
        super().__init__(parent, **kwargs)

        self.title(title)
        self.transient(parent)
        self.grab_set() if modal else None

        self.result = None
        self._create_ui()
        self._center_dialog()

    def _create_ui(self):
        """创建UI - 子类实现"""
        pass

    def _center_dialog(self):
        """居中显示"""
        self.update_idletasks()
        parent_x = self.master.winfo_rootx()
        parent_y = self.master.winfo_rooty()
        parent_w = self.master.winfo_width()
        parent_h = self.master.winfo_height()

        dialog_w = self.winfo_width()
        dialog_h = self.winfo_height()

        x = parent_x + (parent_w - dialog_w) // 2
        y = parent_y + (parent_h - dialog_h) // 2

        self.geometry(f"+{x}+{y}")

    def show(self) -> any:
        """显示对话框并返回结果"""
        self.wait_window()
        return self.result


class ConfirmDialog(BaseDialog):
    """确认对话框"""

    def __init__(
        self,
        parent,
        title: str = "确认",
        message: str = "",
        confirm_text: str = "确定",
        cancel_text: str = "取消",
        confirm_type: str = "primary",
        **kwargs
    ):
        self.message = message
        self.confirm_text = confirm_text
        self.cancel_text = cancel_text
        self.confirm_type = confirm_type

        super().__init__(parent, title=title, **kwargs)

        self.geometry("400x180")

    def _create_ui(self):
        """创建UI"""
        # 消息区域
        msg_frame = tk.Frame(self, bg=COLORS["bg_card"])
        msg_frame.pack(fill=tk.BOTH, expand=True, padx=PADDING["large"], pady=PADDING["large"])

        # 图标
        icon_label = tk.Label(
            msg_frame,
            text="❓",
            font=("Segoe UI Symbol", 24),
            bg=COLORS["bg_card"],
        )
        icon_label.pack(pady=(0, PADDING["medium"]))

        # 消息文本
        msg_label = tk.Label(
            msg_frame,
            text=self.message,
            font=FONTS["body"],
            fg=COLORS["text_body"],
            bg=COLORS["bg_card"],
            wraplength=350,
            justify=tk.CENTER,
        )
        msg_label.pack()

        # 按钮区域
        btn_frame = tk.Frame(self, bg=COLORS["bg_card"])
        btn_frame.pack(fill=tk.X, padx=PADDING["large"], pady=PADDING["medium"])

        # 取消按钮
        cancel_btn = tk.Button(
            btn_frame,
            text=self.cancel_text,
            font=FONTS["body"],
            bg=COLORS["bg_card"],
            fg=COLORS["text_body"],
            relief="solid",
            cursor="hand2",
            padx=25,
            pady=8,
            command=self._on_cancel,
        )
        cancel_btn.pack(side=tk.LEFT)

        # 确认按钮
        confirm_colors = {
            "primary": COLORS["primary"],
            "danger": COLORS["error"],
            "success": COLORS["success"],
            "warning": COLORS["warning"],
        }
        confirm_btn = tk.Button(
            btn_frame,
            text=self.confirm_text,
            font=FONTS["body"],
            bg=confirm_colors.get(self.confirm_type, COLORS["primary"]),
            fg="white",
            relief="flat",
            cursor="hand2",
            padx=25,
            pady=8,
            command=self._on_confirm,
        )
        confirm_btn.pack(side=tk.RIGHT)

    def _on_confirm(self):
        """确认"""
        self.result = True
        self.destroy()

    def _on_cancel(self):
        """取消"""
        self.result = False
        self.destroy()


class AlertDialog(BaseDialog):
    """提示对话框"""

    def __init__(
        self,
        parent,
        title: str = "提示",
        message: str = "",
        alert_type: str = "info",
        **kwargs
    ):
        self.message = message
        self.alert_type = alert_type

        icon_map = {
            "info": "ℹ️",
            "success": "✅",
            "warning": "⚠️",
            "error": "❌",
        }

        super().__init__(parent, title=title, **kwargs)

        self.geometry("400x180")

    def _create_ui(self):
        """创建UI"""
        # 消息区域
        msg_frame = tk.Frame(self, bg=COLORS["bg_card"])
        msg_frame.pack(fill=tk.BOTH, expand=True, padx=PADDING["large"], pady=PADDING["large"])

        # 图标
        icon_map = {
            "info": "ℹ️",
            "success": "✅",
            "warning": "⚠️",
            "error": "❌",
        }
        icon_label = tk.Label(
            msg_frame,
            text=icon_map.get(self.alert_type, "ℹ️"),
            font=("Segoe UI Symbol", 24),
            bg=COLORS["bg_card"],
        )
        icon_label.pack(pady=(0, PADDING["medium"]))

        # 消息文本
        msg_label = tk.Label(
            msg_frame,
            text=self.message,
            font=FONTS["body"],
            fg=COLORS["text_body"],
            bg=COLORS["bg_card"],
            wraplength=350,
            justify=tk.CENTER,
        )
        msg_label.pack()

        # 确定按钮
        btn_frame = tk.Frame(self, bg=COLORS["bg_card"])
        btn_frame.pack(fill=tk.X, padx=PADDING["large"], pady=PADDING["medium"])

        ok_btn = tk.Button(
            btn_frame,
            text="确定",
            font=FONTS["body"],
            bg=COLORS["primary"],
            fg="white",
            relief="flat",
            cursor="hand2",
            padx=25,
            pady=8,
            command=self.destroy,
        )
        ok_btn.pack()


class InputDialog(BaseDialog):
    """输入对话框"""

    def __init__(
        self,
        parent,
        title: str = "输入",
        message: str = "",
        default_value: str = "",
        placeholder: str = "",
        **kwargs
    ):
        self.message = message
        self.default_value = default_value
        self.placeholder = placeholder

        super().__init__(parent, title=title, **kwargs)

        self.geometry("400x220")

    def _create_ui(self):
        """创建UI"""
        # 内容区域
        content_frame = tk.Frame(self, bg=COLORS["bg_card"])
        content_frame.pack(fill=tk.BOTH, expand=True, padx=PADDING["large"], pady=PADDING["large"])

        # 消息
        if self.message:
            msg_label = tk.Label(
                content_frame,
                text=self.message,
                font=FONTS["body"],
                fg=COLORS["text_body"],
                bg=COLORS["bg_card"],
            )
            msg_label.pack(pady=(0, PADDING["medium"]))

        # 输入框
        self.input_var = tk.StringVar(value=self.default_value)
        self.entry = tk.Entry(
            content_frame,
            textvariable=self.input_var,
            font=FONTS["body"],
            bg="white",
            fg=COLORS["text_body"],
            relief="solid",
            bd=1,
        )
        self.entry.pack(fill=tk.X, pady=PADDING["medium"])
        self.entry.select_range(0, tk.END)
        self.entry.focus()

        # 按钮区域
        btn_frame = tk.Frame(self, bg=COLORS["bg_card"])
        btn_frame.pack(fill=tk.X, padx=PADDING["large"], pady=PADDING["medium"])

        # 取消按钮
        cancel_btn = tk.Button(
            btn_frame,
            text="取消",
            font=FONTS["body"],
            bg=COLORS["bg_card"],
            fg=COLORS["text_body"],
            relief="solid",
            cursor="hand2",
            padx=20,
            pady=8,
            command=self._on_cancel,
        )
        cancel_btn.pack(side=tk.LEFT)

        # 确定按钮
        ok_btn = tk.Button(
            btn_frame,
            text="确定",
            font=FONTS["body"],
            bg=COLORS["primary"],
            fg="white",
            relief="flat",
            cursor="hand2",
            padx=20,
            pady=8,
            command=self._on_confirm,
        )
        ok_btn.pack(side=tk.RIGHT)

        # 绑定回车键
        self.entry.bind("<Return>", lambda e: self._on_confirm())

    def _on_confirm(self):
        """确认"""
        self.result = self.input_var.get()
        self.destroy()

    def _on_cancel(self):
        """取消"""
        self.result = None
        self.destroy()

    def get_value(self) -> str:
        """获取输入值"""
        return self.result


class ProgressDialog(BaseDialog):
    """进度对话框"""

    def __init__(
        self,
        parent,
        title: str = "处理中",
        message: str = "请稍候...",
        **kwargs
    ):
        self.message = message

        super().__init__(parent, title=title, modal=False, **kwargs)

        self.geometry("400x150")
        self.resizable(False, False)

    def _create_ui(self):
        """创建UI"""
        # 内容区域
        content_frame = tk.Frame(self, bg=COLORS["bg_card"])
        content_frame.pack(fill=tk.BOTH, expand=True, padx=PADDING["large"], pady=PADDING["large"])

        # 消息
        self.msg_label = tk.Label(
            content_frame,
            text=self.message,
            font=FONTS["body"],
            fg=COLORS["text_body"],
            bg=COLORS["bg_card"],
        )
        self.msg_label.pack(pady=(0, PADDING["medium"]))

        # 进度条
        self.progress = ttk.Progressbar(
            content_frame,
            mode="indeterminate",
            length=350,
        )
        self.progress.pack()
        self.progress.start(10)

        # 取消按钮
        btn_frame = tk.Frame(self, bg=COLORS["bg_card"])
        btn_frame.pack(fill=tk.X, padx=PADDING["large"], pady=PADDING["medium"])

        cancel_btn = tk.Button(
            btn_frame,
            text="取消",
            font=FONTS["body"],
            bg=COLORS["bg_card"],
            fg=COLORS["text_body"],
            relief="solid",
            cursor="hand2",
            padx=20,
            pady=8,
            command=self._on_cancel,
        )
        cancel_btn.pack()

    def update_message(self, message: str):
        """更新消息"""
        self.msg_label.config(text=message)
        self.update_idletasks()

    def _on_cancel(self):
        """取消"""
        self.result = False
        self.progress.stop()
        self.destroy()

    def close(self):
        """关闭对话框"""
        self.progress.stop()
        self.result = True
        self.destroy()


class LoadingOverlay(tk.Frame):
    """加载遮罩层"""

    def __init__(self, parent, message: str = "加载中...", **kwargs):
        super().__init__(parent, **kwargs)

        self.message = message

        self.config(bg="white", alpha=0.9)

        self._create_ui()

    def _create_ui(self):
        """创建UI"""
        # 居中容器
        center_frame = tk.Frame(self, bg="white")
        center_frame.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

        # 加载动画
        self.spinner = tk.Label(
            center_frame,
            text="⏳",
            font=("Segoe UI Symbol", 24),
            bg="white",
        )
        self.spinner.pack()

        # 消息
        self.msg_label = tk.Label(
            center_frame,
            text=self.message,
            font=FONTS["body"],
            fg=COLORS["text_body"],
            bg="white",
        )
        self.msg_label.pack(pady=PADDING["medium"])

    def update_message(self, message: str):
        """更新消息"""
        self.msg_label.config(text=message)
        self.update_idletasks()


# 便捷函数
def confirm(parent, message: str, title: str = "确认") -> bool:
    """显示确认对话框"""
    dialog = ConfirmDialog(parent, title=title, message=message)
    return dialog.show()


def alert(parent, message: str, title: str = "提示", alert_type: str = "info"):
    """显示提示对话框"""
    dialog = AlertDialog(parent, title=title, message=message, alert_type=alert_type)
    dialog.show()


def input_value(parent, message: str, title: str = "输入", default: str = "") -> Optional[str]:
    """显示输入对话框"""
    dialog = InputDialog(parent, title=title, message=message, default_value=default)
    return dialog.show()