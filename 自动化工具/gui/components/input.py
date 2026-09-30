#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
输入组件
文件选择、目录选择等输入组件
"""

import tkinter as tk
from tkinter import filedialog, messagebox
import os
from typing import Optional, Callable

from gui.styles import COLORS, FONTS, PADDING


class FileInput(tk.Frame):
    """文件输入组件

    带浏览按钮的文件输入框
    """

    def __init__(
        self,
        parent,
        label: str = "",
        file_types: list = None,
        default_value: str = "",
        on_change: Optional[Callable] = None,
        **kwargs
    ):
        """
        初始化文件输入

        Args:
            parent: 父组件
            label: 标签文本
            file_types: 文件类型过滤器，如 [("Excel文件", "*.xlsx *.xls")]
            default_value: 默认值
            on_change: 值改变回调
            **kwargs: 其他参数
        """
        super().__init__(parent, **kwargs)

        self.label = label
        self.file_types = file_types or [("所有文件", "*.*")]
        self.on_change = on_change
        self.file_var = tk.StringVar(value=default_value)

        self.config(bg=COLORS["bg_card"])

        self._create_ui()

    def _create_ui(self):
        """创建UI"""
        # 标签
        if self.label:
            label = tk.Label(
                self,
                text=self.label,
                font=FONTS["body"],
                fg=COLORS["text_body"],
                bg=COLORS["bg_card"],
            )
            label.pack(anchor="w", pady=(0, PADDING["small"]))

        # 输入框和按钮容器
        input_frame = tk.Frame(self, bg=COLORS["bg_card"])
        input_frame.pack(fill=tk.X)

        # 文件路径输入框
        self.entry = tk.Entry(
            input_frame,
            textvariable=self.file_var,
            font=FONTS["body"],
            bg="white",
            fg=COLORS["text_body"],
            relief="solid",
            bd=1,
            highlightbackground=COLORS["bg_border"],
            highlightthickness=1,
        )
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, PADDING["medium"]))
        self.entry.bind("<KeyRelease>", self._on_value_change)

        # 浏览按钮
        self.browse_btn = tk.Button(
            input_frame,
            text="浏览",
            font=FONTS["body"],
            bg=COLORS["primary"],
            fg="white",
            relief="flat",
            cursor="hand2",
            padx=15,
            pady=5,
            command=self._browse,
        )
        self.browse_btn.pack(side=tk.RIGHT)

        # 提示标签
        self.hint_label = tk.Label(
            self,
            text="",
            font=FONTS["small"],
            fg=COLORS["text_hint"],
            bg=COLORS["bg_card"],
        )
        self.hint_label.pack(anchor="w", pady=(PADDING["small"], 0))

    def _browse(self):
        """浏览文件"""
        file_path = filedialog.askopenfilename(
            title=self.label or "选择文件",
            filetypes=self.file_types,
        )

        if file_path:
            self.file_var.set(file_path)
            self._on_value_change()

    def _on_value_change(self, event=None):
        """值改变回调"""
        if self.on_change:
            self.on_change(self.get_value())

    def get_value(self) -> str:
        """获取文件路径"""
        return self.file_var.get()

    def set_value(self, value: str):
        """设置文件路径"""
        self.file_var.set(value)

    def set_hint(self, text: str):
        """设置提示"""
        self.hint_label.config(text=text)

    def set_error(self, error: str):
        """显示错误"""
        self.hint_label.config(text=error, fg=COLORS["error"])

    def clear_error(self):
        """清除错误"""
        self.hint_label.config(text="", fg=COLORS["text_hint"])


class DirectoryInput(tk.Frame):
    """目录输入组件

    带浏览按钮的目录选择框
    """

    def __init__(
        self,
        parent,
        label: str = "",
        default_value: str = "",
        on_change: Optional[Callable] = None,
        **kwargs
    ):
        super().__init__(parent, **kwargs)

        self.label = label
        self.on_change = on_change
        self.dir_var = tk.StringVar(value=default_value)

        self.config(bg=COLORS["bg_card"])

        self._create_ui()

    def _create_ui(self):
        """创建UI"""
        # 标签
        if self.label:
            label = tk.Label(
                self,
                text=self.label,
                font=FONTS["body"],
                fg=COLORS["text_body"],
                bg=COLORS["bg_card"],
            )
            label.pack(anchor="w", pady=(0, PADDING["small"]))

        # 输入框和按钮容器
        input_frame = tk.Frame(self, bg=COLORS["bg_card"])
        input_frame.pack(fill=tk.X)

        # 目录路径输入框
        self.entry = tk.Entry(
            input_frame,
            textvariable=self.dir_var,
            font=FONTS["body"],
            bg="white",
            fg=COLORS["text_body"],
            relief="solid",
            bd=1,
        )
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, PADDING["medium"]))
        self.entry.bind("<KeyRelease>", self._on_value_change)

        # 浏览按钮
        self.browse_btn = tk.Button(
            input_frame,
            text="浏览",
            font=FONTS["body"],
            bg=COLORS["primary"],
            fg="white",
            relief="flat",
            cursor="hand2",
            padx=15,
            pady=5,
            command=self._browse,
        )
        self.browse_btn.pack(side=tk.RIGHT)

    def _browse(self):
        """浏览目录"""
        dir_path = filedialog.askdirectory(title=self.label or "选择目录")

        if dir_path:
            self.dir_var.set(dir_path)
            self._on_value_change()

    def _on_value_change(self, event=None):
        """值改变回调"""
        if self.on_change:
            self.on_change(self.get_value())

    def get_value(self) -> str:
        """获取目录路径"""
        return self.dir_var.get()

    def set_value(self, value: str):
        """设置目录路径"""
        self.dir_var.set(value)


class LabelInput(tk.Frame):
    """标签输入组件

    带标签的输入框
    """

    def __init__(
        self,
        parent,
        label: str = "",
        default_value: str = "",
        placeholder: str = "",
        on_change: Optional[Callable] = None,
        **kwargs
    ):
        super().__init__(parent, **kwargs)

        self.label_text = label
        self.on_change = on_change
        self.value_var = tk.StringVar(value=default_value)
        self.placeholder = placeholder

        self.config(bg=COLORS["bg_card"])

        self._create_ui()

    def _create_ui(self):
        """创建UI"""
        # 标签
        if self.label_text:
            label = tk.Label(
                self,
                text=self.label_text,
                font=FONTS["body"],
                fg=COLORS["text_body"],
                bg=COLORS["bg_card"],
            )
            label.pack(anchor="w", pady=(0, PADDING["small"]))

        # 输入框
        self.entry = tk.Entry(
            self,
            textvariable=self.value_var,
            font=FONTS["body"],
            bg="white",
            fg=COLORS["text_body"],
            relief="solid",
            bd=1,
        )
        self.entry.pack(fill=tk.X)
        self.entry.bind("<KeyRelease>", self._on_value_change)

        # 占位符
        if self.placeholder:
            self._set_placeholder()

    def _set_placeholder(self):
        """设置占位符"""
        self.entry.insert(0, self.placeholder)
        self.entry.config(fg=COLORS["text_hint"])

        def on_focus_in(event):
            if self.entry.get() == self.placeholder:
                self.entry.delete(0, tk.END)
                self.entry.config(fg=COLORS["text_body"])

        def on_focus_out(event):
            if not self.entry.get():
                self.entry.insert(0, self.placeholder)
                self.entry.config(fg=COLORS["text_hint"])

        self.entry.bind("<FocusIn>", on_focus_in)
        self.entry.bind("<FocusOut>", on_focus_out)

    def _on_value_change(self, event=None):
        """值改变回调"""
        if self.on_change:
            self.on_change(self.get_value())

    def get_value(self) -> str:
        """获取值"""
        value = self.value_var.get()
        if value == self.placeholder:
            return ""
        return value

    def set_value(self, value: str):
        """设置值"""
        self.value_var.set(value)


class NumberInput(LabelInput):
    """数字输入组件"""

    def __init__(self, parent, label: str = "", min_value: float = None, max_value: float = None, **kwargs):
        self.min_value = min_value
        self.max_value = max_value
        super().__init__(parent, label=label, **kwargs)

    def get_value(self) -> float:
        """获取数值"""
        try:
            value = float(super().get_value())
            if self.min_value is not None and value < self.min_value:
                return self.min_value
            if self.max_value is not None and value > self.max_value:
                return self.max_value
            return value
        except ValueError:
            return 0.0


class TextArea(tk.Frame):
    """文本区域组件"""

    def __init__(
        self,
        parent,
        label: str = "",
        height: int = 5,
        readonly: bool = False,
        **kwargs
    ):
        super().__init__(parent, **kwargs)

        self.label_text = label
        self.readonly = readonly

        self.config(bg=COLORS["bg_card"])

        self._create_ui(height)

    def _create_ui(self, height: int):
        """创建UI"""
        # 标签
        if self.label_text:
            label = tk.Label(
                self,
                text=self.label_text,
                font=FONTS["body"],
                fg=COLORS["text_body"],
                bg=COLORS["bg_card"],
            )
            label.pack(anchor="w", pady=(0, PADDING["small"]))

        # 文本框
        self.text = tk.Text(
            self,
            font=FONTS["body"],
            height=height,
            bg="white" if not self.readonly else COLORS["bg_main"],
            fg=COLORS["text_body"],
            relief="solid",
            bd=1,
            wrap=tk.WORD,
        )
        self.text.pack(fill=tk.BOTH, expand=True)

        if self.readonly:
            self.text.config(state="disabled")

    def get_value(self) -> str:
        """获取文本"""
        return self.text.get("1.0", tk.END).strip()

    def set_value(self, text: str):
        """设置文本"""
        self.text.config(state="normal")
        self.text.delete("1.0", tk.END)
        self.text.insert("1.0", text)
        if self.readonly:
            self.text.config(state="disabled")

    def append(self, text: str):
        """追加文本"""
        self.text.config(state="normal")
        self.text.insert(tk.END, text)
        self.text.see(tk.END)
        if self.readonly:
            self.text.config(state="disabled")

    def clear(self):
        """清空文本"""
        self.set_value("")


class SearchInput(tk.Frame):
    """搜索输入组件"""

    def __init__(
        self,
        parent,
        placeholder: str = "搜索...",
        on_search: Optional[Callable] = None,
        **kwargs
    ):
        super().__init__(parent, **kwargs)

        self.placeholder = placeholder
        self.on_search = on_search

        self.config(bg=COLORS["bg_card"])

        self._create_ui()

    def _create_ui(self):
        """创建UI"""
        # 搜索框容器
        search_frame = tk.Frame(
            self,
            bg="white",
            relief="solid",
            bd=1,
        )
        search_frame.pack(fill=tk.X)

        # 搜索图标
        self.search_icon = tk.Label(
            search_frame,
            text="🔍",
            font=FONTS["small"],
            bg="white",
        )
        self.search_icon.pack(side=tk.LEFT, padx=8)

        # 输入框
        self.entry = tk.Entry(
            search_frame,
            font=FONTS["body"],
            bg="white",
            fg=COLORS["text_body"],
            relief="flat",
            bd=0,
        )
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8), pady=8)
        self.entry.insert(0, self.placeholder)
        self.entry.config(fg=COLORS["text_hint"])

        # 绑定事件
        self.entry.bind("<FocusIn>", self._on_focus_in)
        self.entry.bind("<FocusOut>", self._on_focus_out)
        self.entry.bind("<Return>", lambda e: self._on_search())

    def _on_focus_in(self, event):
        """获得焦点"""
        if self.entry.get() == self.placeholder:
            self.entry.delete(0, tk.END)
            self.entry.config(fg=COLORS["text_body"])

    def _on_focus_out(self, event):
        """失去焦点"""
        if not self.entry.get():
            self.entry.insert(0, self.placeholder)
            self.entry.config(fg=COLORS["text_hint"])

    def _on_search(self):
        """搜索"""
        if self.on_search and self.entry.get() != self.placeholder:
            self.on_search(self.entry.get())

    def get_value(self) -> str:
        """获取搜索值"""
        value = self.entry.get()
        if value == self.placeholder:
            return ""
        return value