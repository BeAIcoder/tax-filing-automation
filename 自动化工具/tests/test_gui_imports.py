#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GUI 导入冒烟测试
"""

from gui.components import TextArea
from gui.frames import InputFrame


def test_text_area_is_exported_from_components():
    """TextArea 应从组件包正确导出"""
    assert TextArea.__name__ == "TextArea"


def test_input_frame_imports_successfully():
    """输入页应能完成模块级导入"""
    assert InputFrame.__name__ == "InputFrame"
