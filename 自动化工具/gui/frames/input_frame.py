#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
输入页面 - 重构版
实现文件选择和拖拽功能

特性：
- 使用新组件库（FileInput, DirectoryInput, TextArea）
- 支持主题刷新
- 集成数据管理服务
"""

import tkinter as tk
from tkinter import filedialog, messagebox
import os

from gui.styles import COLORS, FONTS, PADDING
from gui.components import FileInput, DirectoryInput, TextArea, ThemedButton, ThemedCard


class InputFrame(tk.Frame):
    """输入页面（重构版）"""

    def __init__(self, parent, app):
        super().__init__(parent, bg=COLORS['bg_card'])
        self.app = app
        self._create_ui()

    def _create_ui(self):
        """创建界面"""
        # 标题
        title_label = tk.Label(
            self,
            text="文件输入",
            font=FONTS['title'],
            fg=COLORS['text_title'],
            bg=COLORS['bg_card']
        )
        title_label.pack(pady=PADDING['large'])

        # 内容容器
        content_frame = tk.Frame(self, bg=COLORS['bg_card'])
        content_frame.pack(fill=tk.BOTH, expand=True, padx=PADDING['large'])

        # 财务数据文件选择区
        self.data_file_input = FileInput(
            content_frame,
            label="财务数据文件",
            file_types=[
                ("Excel文件", "*.xlsx *.xls"),
                ("所有文件", "*.*")
            ],
            on_change=self._on_data_file_change
        )
        self.data_file_input.set_hint("支持 .xlsx 和 .xls 格式")
        self.data_file_input.pack(fill=tk.X, pady=(0, PADDING['medium']))

        # 模板文件选择区
        self.template_file_input = FileInput(
            content_frame,
            label="底稿模板文件（可选）",
            file_types=[
                ("Excel文件", "*.xlsx *.xls"),
                ("所有文件", "*.*")
            ],
            on_change=self._on_template_file_change
        )
        self.template_file_input.set_value("使用默认模板")
        self.template_file_input.set_hint("如不选择，将使用系统默认模板")
        self.template_file_input.pack(fill=tk.X, pady=(0, PADDING['medium']))

        # 输出目录选择区
        default_output = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "生成的底稿"
        )
        self.output_dir_input = DirectoryInput(
            content_frame,
            label="输出目录",
            default_value=default_output,
            on_change=self._on_output_dir_change
        )
        self.output_dir_input.pack(fill=tk.X, pady=(0, PADDING['medium']))

        # 文件预览区
        preview_card = ThemedCard(content_frame, title="文件预览")
        preview_card.pack(fill=tk.BOTH, expand=True, pady=(0, PADDING['medium']))

        self.preview_text = TextArea(
            preview_card.get_content_frame(),
            height=8,
            readonly=True
        )
        self.preview_text.set_value("请选择财务数据文件以预览内容...")
        self.preview_text.pack(fill=tk.BOTH, expand=True)

        # 按钮区域
        button_frame = tk.Frame(content_frame, bg=COLORS['bg_card'])
        button_frame.pack(fill=tk.X)

        # 下一步按钮
        next_btn = ThemedButton(
            button_frame,
            text="下一步：参数配置",
            command=self._next_step,
            button_type="primary",
            size="large"
        )
        next_btn.pack(side=tk.RIGHT)

    def _on_data_file_change(self, file_path: str):
        """财务数据文件变化回调"""
        if file_path and os.path.exists(file_path):
            self.app.data_manager.set('input_file', file_path)
            self._preview_file(file_path)
            self.app.update_status(f"已加载文件: {os.path.basename(file_path)}")

    def _on_template_file_change(self, file_path: str):
        """模板文件变化回调"""
        self.app.data_manager.set('template_file', file_path)

    def _on_output_dir_change(self, dir_path: str):
        """输出目录变化回调"""
        self.app.data_manager.set('output_dir', dir_path)

    def _preview_file(self, file_path):
        """预览文件内容"""
        try:
            from openpyxl import load_workbook

            wb = load_workbook(file_path, read_only=True)
            sheet_names = wb.sheetnames

            preview_content = f"文件: {os.path.basename(file_path)}\n"
            preview_content += f"工作表数量: {len(sheet_names)}\n"
            preview_content += f"工作表列表:\n"
            for name in sheet_names:
                preview_content += f"  - {name}\n"

            self.preview_text.set_value(preview_content)

            wb.close()

        except Exception as e:
            self.preview_text.set_value(f"无法读取文件: {str(e)}")

    def _next_step(self):
        """进入下一步"""
        input_file = self.data_file_input.get_value()
        if not input_file or not os.path.exists(input_file):
            messagebox.showwarning("提示", "请先选择财务数据文件")
            return

        output_dir = self.output_dir_input.get_value()
        if output_dir:
            self.app.data_manager.set('output_dir', output_dir)

        self.app._on_nav_click(self.app._show_config, 'config')

    def refresh_theme(self):
        """刷新主题"""
        self.configure(bg=COLORS['bg_card'])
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