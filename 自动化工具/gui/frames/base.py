#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
基础Frame类
所有页面Frame的基类
"""

import tkinter as tk
from typing import Optional, Dict, Any

from gui.styles import COLORS, FONTS, PADDING


class BaseFrame(tk.Frame):
    """页面基类

    所有页面Frame的基类，提供统一的接口和生命周期管理
    """

    def __init__(self, parent, app: 'TaxApplication', **kwargs):
        """
        初始化页面

        Args:
            parent: 父组件
            app: 应用实例
            **kwargs: 其他参数
        """
        frame_kwargs = {"bg": COLORS["bg_card"]}
        frame_kwargs.update(kwargs)

        super().__init__(parent, **frame_kwargs)

        self.app = app
        self.components: Dict[str, Any] = {}
        self.is_loaded = False

        self._init_components()
        self._setup_ui()
        self._bind_events()

    def _init_components(self):
        """初始化组件

        子类可重写此方法来初始化组件
        """
        pass

    def _setup_ui(self):
        """设置UI

        子类必须重写此方法来创建UI
        """
        raise NotImplementedError("_setup_ui must be implemented by subclass")

    def _bind_events(self):
        """绑定事件

        子类可重写此方法来绑定事件
        """
        pass

    def on_show(self, **kwargs):
        """页面显示时调用

        Args:
            **kwargs: 显示时传递的参数
        """
        self.is_loaded = True

    def on_hide(self):
        """页面隐藏时调用"""
        pass

    def update_status(self, message: str):
        """更新状态栏

        Args:
            message: 状态消息
        """
        if hasattr(self.app, 'update_status'):
            self.app.update_status(message)

    def get_data(self, key: str, default=None) -> Any:
        """获取应用数据

        Args:
            key: 数据键名
            default: 默认值

        Returns:
            数据值
        """
        if hasattr(self.app, 'data_manager'):
            return self.app.data_manager.get(key, default)
        return default

    def set_data(self, key: str, value: Any):
        """设置应用数据

        Args:
            key: 数据键名
            value: 数据值
        """
        if hasattr(self.app, 'data_manager'):
            self.app.data_manager.set(key, value)

    def navigate_to(self, frame_id: str, **kwargs):
        """导航到指定页面

        Args:
            frame_id: 页面标识符
            **kwargs: 传递给目标页面的参数
        """
        if hasattr(self.app, 'nav_service'):
            self.app.nav_service.navigate_to(frame_id, **kwargs)

    def go_back(self):
        """返回上一页"""
        if hasattr(self.app, 'nav_service'):
            self.app.nav_service.go_back()

    def can_go_back(self) -> bool:
        """是否可以返回

        Returns:
            是否可以返回
        """
        if hasattr(self.app, 'nav_service'):
            return self.app.nav_service.can_go_back()
        return False


class TitleMixin:
    """标题混合类

    为页面添加标题功能
    """

    def create_title(self, parent, title: str, subtitle: str = None):
        """创建标题区域

        Args:
            parent: 父组件
            title: 主标题
            subtitle: 副标题（可选）
        """
        title_frame = tk.Frame(parent, bg=COLORS["bg_card"])
        title_frame.pack(fill=tk.X, pady=PADDING["large"])

        # 主标题
        title_label = tk.Label(
            title_frame,
            text=title,
            font=FONTS["title"],
            fg=COLORS["text_title"],
            bg=COLORS["bg_card"],
        )
        title_label.pack()

        # 副标题
        if subtitle:
            subtitle_label = tk.Label(
                title_frame,
                text=subtitle,
                font=FONTS["body"],
                fg=COLORS["text_hint"],
                bg=COLORS["bg_card"],
            )
            subtitle_label.pack(pady=(PADDING["small"], 0))

        return title_frame


class ButtonBarMixin:
    """按钮栏混合类

    为页面添加标准的按钮栏
    """

    def create_button_bar(self, parent, buttons: list = None):
        """创建按钮栏

        Args:
            parent: 父组件
            buttons: 按钮配置列表，每个元素为字典
                [
                    {"text": "按钮文本", "command": callback, "type": "primary"},
                    ...
                ]

        Returns:
            按钮栏Frame
        """
        button_frame = tk.Frame(parent, bg=COLORS["bg_card"])
        button_frame.pack(fill=tk.X, padx=PADDING["large"], pady=PADDING["large"])

        if buttons:
            from gui.components.button import ThemedButton

            for i, btn_config in enumerate(reversed(buttons)):
                btn = ThemedButton(
                    button_frame,
                    text=btn_config.get("text", ""),
                    command=btn_config.get("command"),
                    button_type=btn_config.get("type", "secondary"),
                )
                btn.pack(side=tk.RIGHT, padx=(PADDING["medium"] if i > 0 else 0, 0))

        return button_frame


class LoadingMixin:
    """加载状态混合类

    为页面添加加载状态功能
    """

    def __init__(self):
        self._loading_overlay = None

    def show_loading(self, message: str = "加载中..."):
        """显示加载遮罩

        Args:
            message: 加载消息
        """
        if self._loading_overlay:
            self._loading_overlay.destroy()

        self._loading_overlay = tk.Frame(self, bg=COLORS["bg_card"], alpha=0.9)
        self._loading_overlay.place(relx=0, rely=0, relwidth=1, relheight=1)

        # 居中容器
        center = tk.Frame(self._loading_overlay, bg=COLORS["bg_card"])
        center.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

        # 加载图标
        spinner = tk.Label(
            center,
            text="⏳",
            font=("Segoe UI Symbol", 32),
            bg=COLORS["bg_card"],
        )
        spinner.pack()

        # 消息
        msg = tk.Label(
            center,
            text=message,
            font=FONTS["body"],
            fg=COLORS["text_body"],
            bg=COLORS["bg_card"],
        )
        msg.pack(pady=PADDING["medium"])

        self.update_idletasks()

    def hide_loading(self):
        """隐藏加载遮罩"""
        if self._loading_overlay:
            self._loading_overlay.destroy()
            self._loading_overlay = None

    def update_loading_message(self, message: str):
        """更新加载消息

        Args:
            message: 新的加载消息
        """
        # 简化实现
        pass


class ValidationMixin:
    """验证混合类

    为页面添加表单验证功能
    """

    def validate_required(self, value: str, field_name: str = "此字段") -> bool:
        """验证必填字段

        Args:
            value: 字段值
            field_name: 字段名称

        Returns:
            是否有效
        """
        if not value or not str(value).strip():
            self.show_validation_error(f"{field_name}不能为空")
            return False
        return True

    def validate_number(self, value: str, min_val: float = None,
                         max_val: float = None, field_name: str = "此字段") -> bool:
        """验证数值字段

        Args:
            value: 字段值
            min_val: 最小值
            max_val: 最大值
            field_name: 字段名称

        Returns:
            是否有效
        """
        try:
            num = float(value)

            if min_val is not None and num < min_val:
                self.show_validation_error(f"{field_name}不能小于{min_val}")
                return False

            if max_val is not None and num > max_val:
                self.show_validation_error(f"{field_name}不能大于{max_val}")
                return False

            return True

        except ValueError:
            self.show_validation_error(f"{field_name}必须是有效的数字")
            return False

    def show_validation_error(self, message: str):
        """显示验证错误

        Args:
            message: 错误消息
        """
        from tkinter import messagebox
        messagebox.showwarning("验证错误", message)
