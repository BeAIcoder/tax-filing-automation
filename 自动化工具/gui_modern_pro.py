#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
兼容旧入口的 GUI 启动器。

历史文档和部分打包流程仍引用 gui_modern_pro.py，实际 GUI 实现已迁移到
gui/app.py。保留这个薄封装可以避免旧入口失效。
"""

from gui.app import main


if __name__ == "__main__":
    main()
