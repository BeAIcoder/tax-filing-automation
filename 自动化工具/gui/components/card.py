#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
卡片组件
统一的卡片容器实现
"""

import tkinter as tk
from typing import Optional, Dict, Any

from gui.styles import COLORS, FONTS, PADDING


class ThemedCard(tk.Frame):
    """主题卡片容器

    提供统一的卡片样式和交互效果
    """

    def __init__(
        self,
        parent,
        title: str = "",
        padding: int = None,
        border_width: int = 1,
        shadow: bool = False,
        **kwargs
    ):
        """
        初始化卡片

        Args:
            parent: 父组件
            title: 卡片标题（可选）
            padding: 内边距
            border_width: 边框宽度
            shadow: 是否显示阴影
            **kwargs: 其他参数
        """
        self.title = title
        self.custom_padding = padding
        self.border_width = border_width

        # 样式配置
        card_config = {
            "bg": COLORS["bg_card"],
            "relief": "solid",
            "bd": border_width,
            "highlightbackground": COLORS["bg_border"],
            "highlightthickness": 0,
        }
        card_config.update(kwargs)

        super().__init__(parent, **card_config)

        # 内部容器
        self.inner_frame = None
        self._create_content()

    def _create_content(self):
        """创建内容区域"""
        pad = self.custom_padding if self.custom_padding is not None else PADDING["medium"]

        if self.title:
            # 带标题的卡片
            title_label = tk.Label(
                self,
                text=self.title,
                font=FONTS["heading"],
                fg=COLORS["text_title"],
                bg=COLORS["bg_card"],
                pady=PADDING["small"],
                padx=pad,
                anchor="w",
            )
            title_label.pack(fill=tk.X)

            # 分隔线
            separator = tk.Frame(
                self,
                bg=COLORS["bg_border"],
                height=1,
            )
            separator.pack(fill=tk.X, padx=pad)

            # 内容区域
            self.inner_frame = tk.Frame(self, bg=COLORS["bg_card"], padx=pad, pady=pad)
            self.inner_frame.pack(fill=tk.BOTH, expand=True)
        else:
            # 无标题的卡片
            self.inner_frame = tk.Frame(self, bg=COLORS["bg_card"], padx=pad, pady=pad)
            self.inner_frame.pack(fill=tk.BOTH, expand=True)

    def get_content_frame(self) -> tk.Frame:
        """获取内容_frame"""
        return self.inner_frame


class InfoCard(ThemedCard):
    """信息卡片组件

    用于显示单个信息项
    """

    def __init__(
        self,
        parent,
        label: str = "",
        value: str = "",
        value_color: str = None,
        icon: str = None,
        **kwargs
    ):
        super().__init__(parent, **kwargs)

        self.label = label
        self.value_var = tk.StringVar(value=value)
        self.value_color = value_color or COLORS["text_body"]
        self.icon = icon

        self._create_ui()

    def _create_ui(self):
        """创建UI"""
        content = self.get_content_frame()

        # 标签行
        label_frame = tk.Frame(content, bg=COLORS["bg_card"])
        label_frame.pack(fill=tk.X, pady=(0, PADDING["small"]))

        # 图标（如果有）
        if self.icon:
            icon_label = tk.Label(
                label_frame,
                text=self.icon,
                font=FONTS["body"],
                bg=COLORS["bg_card"],
                fg=COLORS["primary"],
            )
            icon_label.pack(side=tk.LEFT, padx=(0, 5))

        # 标签
        label_widget = tk.Label(
            label_frame,
            text=self.label,
            font=FONTS["body"],
            fg=COLORS["text_hint"],
            bg=COLORS["bg_card"],
        )
        label_widget.pack(side=tk.LEFT)

        # 值
        value_widget = tk.Label(
            content,
            textvariable=self.value_var,
            font=(FONTS["body"][0], 16, "bold"),
            fg=self.value_color,
            bg=COLORS["bg_card"],
            anchor="w",
        )
        value_widget.pack(fill=tk.X)

    def set_value(self, value: str):
        """设置值"""
        self.value_var.set(value)

    def get_value(self) -> str:
        """获取值"""
        return self.value_var.get()


class TaxCard(ThemedCard):
    """税务金额卡片

    用于在结果页面显示各类税金金额
    """

    def __init__(
        self,
        parent,
        tax_type: str = "",
        amount: str = "¥0.00",
        icon: str = None,
        **kwargs
    ):
        self.tax_type = tax_type
        self.amount_var = tk.StringVar(value=amount)
        self.icon = icon
        self.color_map = {
            "增值税": COLORS["primary"],
            "附加税": "#8B5CF6",
            "企业所得税": COLORS["success"],
            "印花税": "#F59E0B",
            "残保金": "#EC4899",
            "total": COLORS["success"],
        }

        super().__init__(parent, **kwargs)
        self._create_ui()

    def _create_ui(self):
        """创建UI"""
        content = self.get_content_frame()

        # 税种标签
        label = tk.Label(
            content,
            text=self.tax_type,
            font=FONTS["body"],
            fg=COLORS["text_body"],
            bg=COLORS["bg_card"],
        )
        label.pack(pady=(PADDING["medium"], PADDING["small"]))

        # 金额
        color = self.color_map.get(self.tax_type, COLORS["primary"])
        amount_label = tk.Label(
            content,
            textvariable=self.amount_var,
            font=(FONTS["body"][0], 18, "bold"),
            fg=color,
            bg=COLORS["bg_card"],
        )
        amount_label.pack(pady=PADDING["small"])

    def set_amount(self, amount: str):
        """设置金额"""
        self.amount_var.set(amount)


class StatCard(ThemedCard):
    """统计卡片

    用于显示统计信息和指标
    """

    def __init__(
        self,
        parent,
        title: str = "",
        value: str = "",
        subtitle: str = "",
        trend: str = None,
        **kwargs
    ):
        super().__init__(parent, title=title, **kwargs)

        self.value_var = tk.StringVar(value=value)
        self.subtitle_var = tk.StringVar(value=subtitle)
        self.trend = trend

        self._create_stats_ui()

    def _create_stats_ui(self):
        """创建统计UI"""
        content = self.get_content_frame()

        # 主值
        value_label = tk.Label(
            content,
            textvariable=self.value_var,
            font=(FONTS["title"][0], 28, "bold"),
            fg=COLORS["text_title"],
            bg=COLORS["bg_card"],
        )
        value_label.pack(pady=(PADDING["small"], 0))

        # 副标题
        if self.subtitle_var.get():
            subtitle_label = tk.Label(
                content,
                textvariable=self.subtitle_var,
                font=FONTS["small"],
                fg=COLORS["text_hint"],
                bg=COLORS["bg_card"],
            )
            subtitle_label.pack()

        # 趋势指示
        if self.trend:
            trend_color = COLORS["success"] if self.trend.startswith("+") else COLORS["error"]
            trend_label = tk.Label(
                content,
                text=self.trend,
                font=FONTS["small"],
                fg=trend_color,
                bg=COLORS["bg_card"],
            )
            trend_label.pack(pady=(PADDING["small"], 0))


class CardGrid(tk.Frame):
    """卡片网格容器

    用于排列多个卡片
    """

    def __init__(self, parent, columns: int = 3, gap: int = 10, **kwargs):
        super().__init__(parent, **kwargs)

        self.columns = columns
        self.gap = gap
        self.cards = []
        self.current_row = 0
        self.current_col = 0

        self.config(bg=COLORS["bg_card"])

    def add_card(self, card: tk.Widget) -> tk.Widget:
        """添加卡片"""
        card.grid(
            row=self.current_row,
            column=self.current_col,
            padx=self.gap // 2,
            pady=self.gap // 2,
            sticky="nsew",
        )

        # 配置列权重
        self.columnconfigure(self.current_col, weight=1)

        self.cards.append(card)

        # 更新位置
        self.current_col += 1
        if self.current_col >= self.columns:
            self.current_col = 0
            self.current_row += 1

        return card

    def clear(self):
        """清空所有卡片"""
        for card in self.cards:
            card.destroy()
        self.cards = []
        self.current_row = 0
        self.current_col = 0


class ExpandableCard(ThemedCard):
    """可折叠卡片"""

    def __init__(self, parent, title: str = "", expanded: bool = True, **kwargs):
        self.expanded = expanded
        self._content_frame = None
        self._toggle_btn = None

        super().__init__(parent, title=title, **kwargs)

    def _create_content(self):
        """创建内容"""
        pad = self.custom_padding if self.custom_padding is not None else PADDING["medium"]

        # 标题栏（带折叠按钮）
        header_frame = tk.Frame(self, bg=COLORS["bg_card"])
        header_frame.pack(fill=tk.X)

        # 折叠按钮
        self._toggle_btn = tk.Button(
            header_frame,
            text="▼" if self.expanded else "▶",
            font=FONTS["small"],
            command=self._toggle,
            bg=COLORS["bg_card"],
            fg=COLORS["text_body"],
            relief="flat",
            cursor="hand2",
            width=2,
        )
        self._toggle_btn.pack(side=tk.LEFT, padx=(pad, 0))

        # 标题
        title_label = tk.Label(
            header_frame,
            text=self.title,
            font=FONTS["heading"],
            fg=COLORS["text_title"],
            bg=COLORS["bg_card"],
        )
        title_label.pack(side=tk.LEFT, padx=PADDING["small"])

        # 内容区域
        self._content_frame = tk.Frame(self, bg=COLORS["bg_card"], padx=pad, pady=pad)

        if self.expanded:
            self._content_frame.pack(fill=tk.BOTH, expand=True)

    def _toggle(self):
        """切换折叠状态"""
        self.expanded = not self.expanded

        if self.expanded:
            self._content_frame.pack(fill=tk.BOTH, expand=True)
            self._toggle_btn.config(text="▼")
        else:
            self._content_frame.pack_forget()
            self._toggle_btn.config(text="▶")

    def get_content_frame(self) -> tk.Frame:
        """获取内容_frame"""
        return self._content_frame