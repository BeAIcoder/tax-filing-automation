#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
基础组件类
所有主题化组件的基类
"""

from typing import Optional, Dict, Any


class ThemedComponent:
    """主题化组件基类"""

    def __init__(self, parent, theme: Optional[Dict[str, str]] = None):
        self.parent = parent
        self.theme = theme
        self._style_config = {}

    def get_theme_color(self, key: str, default: str = "#000000") -> str:
        if self.theme:
            return self.theme.get(key, default)
        from gui.styles import COLORS
        return COLORS.get(key, default)

    def get_font(self, font_type: str = "body") -> tuple:
        from gui.styles import FONTS
        return FONTS.get(font_type, FONTS["body"])

    def refresh_theme(self):
        pass
