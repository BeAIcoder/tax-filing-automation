#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
按钮组件
统一风格的按钮实现
"""

import tkinter as tk
from typing import Optional, Callable

from gui.styles import COLORS, FONTS, PADDING


class ThemedButton(tk.Button):
    """主题按钮组件

    提供统一的按钮样式和交互效果
    """

    def __init__(
        self,
        parent,
        text: str = "",
        command: Optional[Callable] = None,
        button_type: str = "primary",
        size: str = "medium",
        icon: Optional[str] = None,
        **kwargs
    ):
        """
        初始化按钮

        Args:
            parent: 父组件
            text: 按钮文本
            command: 点击回调
            button_type: 按钮类型 (primary/secondary/success/warning/danger)
            size: 按钮大小 (small/medium/large)
            icon: 图标文本（如 "✓", "✗" 等）
            **kwargs: 其他参数
        """
        self.button_type = button_type
        self.size = size
        self.icon = icon
        self._original_bg = None

        # 获取样式配置
        style = self._get_style()

        # 合并参数
        btn_kwargs = {
            "text": self._format_text(text),
            "command": command,
            "font": style["font"],
            "bg": style["bg"],
            "fg": style["fg"],
            "relief": style.get("relief", "flat"),
            "cursor": style.get("cursor", "hand2"),
            "padx": style.get("padx", 20),
            "pady": style.get("pady", 8),
            "bd": style.get("bd", 0),
            "highlightthickness": 0,
            "activebackground": style.get("active_bg", style["bg"]),
            "activeforeground": style.get("active_fg", style["fg"]),
        }
        btn_kwargs.update(kwargs)

        super().__init__(parent, **btn_kwargs)

        self._original_bg = style["bg"]
        self._bind_events()

    def _format_text(self, text: str) -> str:
        """格式化文本（添加图标）"""
        if self.icon:
            return f" {self.icon} {text}"
        return text

    def _get_style(self) -> dict:
        """获取按钮样式"""
        styles = {
            "primary": {
                "bg": COLORS["primary"],
                "fg": "white",
                "font": FONTS["body"],
                "padx": 25,
                "pady": 10,
                "active_bg": self._darken_color(COLORS["primary"], 0.1),
            },
            "secondary": {
                "bg": COLORS["bg_card"],
                "fg": COLORS["primary"],
                "font": FONTS["body"],
                "relief": "solid",
                "bd": 1,
                "padx": 20,
                "pady": 8,
                "active_bg": COLORS["bg_border"],
            },
            "success": {
                "bg": COLORS["success"],
                "fg": "white",
                "font": FONTS["body"],
                "padx": 25,
                "pady": 10,
                "active_bg": self._darken_color(COLORS["success"], 0.1),
            },
            "warning": {
                "bg": COLORS["warning"],
                "fg": "white",
                "font": FONTS["body"],
                "padx": 20,
                "pady": 8,
                "active_bg": self._darken_color(COLORS["warning"], 0.1),
            },
            "danger": {
                "bg": COLORS["error"],
                "fg": "white",
                "font": FONTS["body"],
                "padx": 20,
                "pady": 8,
                "active_bg": self._darken_color(COLORS["error"], 0.1),
            },
            "ghost": {
                "bg": "transparent",
                "fg": COLORS["text_body"],
                "font": FONTS["body"],
                "relief": "flat",
                "padx": 15,
                "pady": 5,
                "active_bg": COLORS["bg_border"],
            },
        }

        size_modifiers = {
            "small": {"pady": 5, "padx": 15, "font": FONTS["small"]},
            "medium": {},
            "large": {"pady": 12, "padx": 30, "font": FONTS["heading"]},
        }

        style = styles.get(self.button_type, styles["primary"]).copy()

        # 应用尺寸修改
        if self.size in size_modifiers:
            for key, value in size_modifiers[self.size].items():
                if value:
                    style[key] = value

        return style

    def _darken_color(self, hex_color: str, factor: float) -> str:
        """使颜色变暗"""
        hex_color = hex_color.lstrip('#')
        rgb = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        darkened = tuple(max(0, int(c * (1 - factor))) for c in rgb)
        return f"#{darkened[0]:02x}{darkened[1]:02x}{darkened[2]:02x}"

    def _bind_events(self):
        """绑定鼠标事件"""
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _on_enter(self, event):
        """鼠标进入"""
        style = self._get_style()
        if self.cget("state") != "disabled":
            self.config(bg=style.get("active_bg", style["bg"]))

    def _on_leave(self, event):
        """鼠标离开"""
        style = self._get_style()
        if self.cget("state") != "disabled":
            self.config(bg=style["bg"])

    def set_loading(self, loading: bool = True):
        """设置加载状态"""
        if loading:
            self.config(state="disabled", cursor="watch")
        else:
            self.config(state="normal", cursor="hand2")


class IconButton(tk.Frame):
    """图标按钮（带图标的紧凑按钮）"""

    def __init__(
        self,
        parent,
        icon: str,
        command: Optional[Callable] = None,
        tooltip: str = "",
        size: int = 32,
        **kwargs
    ):
        super().__init__(parent, **kwargs)

        self.icon = icon
        self.command = command

        # 图标按钮样式
        self.config(
            bg=COLORS["bg_card"],
            relief="flat",
            cursor="hand2",
            highlightbackground=COLORS["bg_border"],
            highlightthickness=1,
        )

        # 创建标签
        self.label = tk.Label(
            self,
            text=icon,
            font=("Segoe UI Symbol", size // 3),
            bg=COLORS["bg_card"],
            fg=COLORS["text_body"],
        )
        self.label.pack(fill=tk.BOTH, expand=True)

        # 设置大小
        self.config(width=size, height=size)

        # 绑定事件
        if command:
            self.bind("<Button-1>", lambda e: command())
            self.label.bind("<Button-1>", lambda e: command())

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.label.bind("<Enter>", self._on_enter)
        self.label.bind("<Leave>", self._on_leave)

        # 工具提示
        if tooltip:
            self.bind("<Enter>", lambda e: self._show_tooltip(tooltip))
            self.bind("<Leave>", lambda e: self._hide_tooltip())

    def _on_enter(self, event):
        """鼠标进入"""
        self.config(bg=COLORS["bg_border"])
        self.label.config(bg=COLORS["bg_border"])

    def _on_leave(self, event):
        """鼠标离开"""
        self.config(bg=COLORS["bg_card"])
        self.label.config(bg=COLORS["bg_card"])

    def _show_tooltip(self, text: str):
        """显示工具提示"""
        # 简化实现，可后续增强
        pass

    def _hide_tooltip(self):
        """隐藏工具提示"""
        pass


class ButtonGroup(tk.Frame):
    """按钮组容器"""

    def __init__(self, parent, orientation: str = "horizontal", spacing: int = 10, **kwargs):
        super().__init__(parent, **kwargs)

        self.orientation = orientation
        self.spacing = spacing
        self.buttons = []

        self.config(bg=COLORS["bg_card"])

    def add_button(
        self,
        text: str = "",
        command: Optional[Callable] = None,
        button_type: str = "primary",
        **kwargs
    ) -> ThemedButton:
        """添加按钮"""
        btn = ThemedButton(
            self,
            text=text,
            command=command,
            button_type=button_type,
            **kwargs
        )

        if self.orientation == "horizontal":
            btn.pack(side=tk.LEFT, padx=self.spacing // 2)
        else:
            btn.pack(fill=tk.X, pady=self.spacing // 2)

        self.buttons.append(btn)
        return btn

    def clear(self):
        """清空所有按钮"""
        for btn in self.buttons:
            btn.destroy()
        self.buttons = []


class ToggleButton(tk.Button):
    """开关按钮（两种状态切换）"""

    def __init__(
        self,
        parent,
        on_text: str = "ON",
        off_text: str = "OFF",
        command: Optional[Callable] = None,
        **kwargs
    ):
        self.on_text = on_text
        self.off_text = off_text
        self.command = command
        self._is_on = False

        super().__init__(
            parent,
            text=off_text,
            command=self._toggle,
            bg=COLORS["bg_border"],
            fg="white",
            relief="raised",
            **kwargs
        )

    def _toggle(self):
        """切换状态"""
        self._is_on = not self._is_on
        self.config(
            text=self.on_text if self._is_on else self.off_text,
            bg=COLORS["success"] if self._is_on else COLORS["bg_border"]
        )
        if self.command:
            self.command(self._is_on)

    def get_state(self) -> bool:
        """获取开关状态"""
        return self._is_on

    def set_state(self, state: bool):
        """设置开关状态"""
        self._is_on = state
        self.config(
            text=self.on_text if state else self.off_text,
            bg=COLORS["success"] if state else COLORS["bg_border"]
        )