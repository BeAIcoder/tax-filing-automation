#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主应用窗口 - 重构版
实现主窗口框架和导航系统

特性：
- 集成导航服务
- 集成数据管理服务
- 响应式布局
- 键盘快捷键
- 主题切换支持
"""

import tkinter as tk
from tkinter import ttk
import os
import sys

_parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_repo_root = os.path.dirname(_parent_dir)
sys.path.insert(0, _parent_dir)
if _repo_root not in sys.path:
    sys.path.insert(0, _repo_root)

from gui.styles import COLORS, FONTS, WINDOW, PADDING, NAV_STYLES
from gui.services import NavigationService, DataManager


class TaxApplication(tk.Tk):
    """税金底稿自动填报主应用（重构版）"""

    def __init__(self):
        super().__init__()

        # 配置窗口
        self.title(WINDOW["title"])
        self.geometry(f"{WINDOW['default_width']}x{WINDOW['default_height']}")
        self.minsize(WINDOW["min_width"], WINDOW["min_height"])
        self.configure(bg=COLORS["bg_main"])

        # 初始化服务
        self.nav_service = NavigationService(self)
        self.data_manager = DataManager()

        # 状态变量
        self.current_frame = None
        self.current_frame_id = "home"
        self.frames = {}
        self.theme = "light"  # 主题：light/dark
        self._setup_keyboard_shortcuts()

        # 创建界面
        self._create_ui()

        # 注册导航服务
        self._register_navigation()

        # 居中显示窗口
        self._center_window()

    def _create_ui(self):
        """创建主界面"""
        # 主容器
        self.main_container = tk.Frame(self, bg=COLORS["bg_main"])
        self.main_container.pack(
            fill=tk.BOTH, expand=True, padx=PADDING["large"], pady=PADDING["large"]
        )

        # 左侧导航栏
        self._create_navigation()

        # 底部状态栏
        self._create_status_bar()

        # 右侧内容区域
        self._create_content_area()

    def _create_navigation(self):
        """创建左侧导航栏"""
        nav_frame = tk.Frame(self.main_container, bg=COLORS["bg_card"], width=150)
        nav_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, PADDING["medium"]))
        nav_frame.pack_propagate(False)

        # Logo区域
        logo_frame = tk.Frame(nav_frame, bg=COLORS["primary"], height=80)
        logo_frame.pack(fill=tk.X)
        logo_frame.pack_propagate(False)

        logo_label = tk.Label(
            logo_frame,
            text="税金底稿\n自动填报",
            font=FONTS["heading"],
            fg="white",
            bg=COLORS["primary"],
            justify=tk.CENTER,
        )
        logo_label.pack(expand=True)

        # 导航按钮
        nav_items = [
            ("home", "首页", self._show_home),
            ("input", "文件输入", self._show_input),
            ("config", "参数配置", self._show_config),
            ("process", "计算处理", self._show_process),
            ("result", "结果查看", self._show_result),
        ]

        self.nav_buttons = {}

        for nav_id, text, command in nav_items:
            btn = tk.Button(
                nav_frame,
                text=text,
                font=FONTS["body"],
                bg=COLORS["bg_card"],
                fg=COLORS["text_body"],
                relief="flat",
                cursor="hand2",
                command=lambda cmd=command, nid=nav_id: self._on_nav_click(cmd, nid),
            )
            btn.pack(fill=tk.X, padx=PADDING["small"], pady=PADDING["small"])
            self.nav_buttons[nav_id] = btn

        # 默认选中首页
        self._update_nav_selection("home")

    def _create_content_area(self):
        """创建右侧内容区域"""
        content_frame = tk.Frame(
            self.main_container,
            bg=COLORS["bg_card"],
        )
        content_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # 内容容器
        self.content_container = tk.Frame(content_frame, bg=COLORS["bg_card"])
        self.content_container.pack(
            fill=tk.BOTH, expand=True, padx=PADDING["large"], pady=PADDING["large"]
        )

        # 默认显示首页
        self._show_home()

    def _create_status_bar(self):
        """创建底部状态栏"""
        status_frame = tk.Frame(self, bg=COLORS["bg_border"], height=30)
        status_frame.pack(fill=tk.X, side=tk.BOTTOM)
        status_frame.pack_propagate(False)

        self.status_label = tk.Label(
            status_frame,
            text="就绪",
            font=FONTS["small"],
            fg=COLORS["text_hint"],
            bg=COLORS["bg_border"],
            anchor="w",
            padx=PADDING["medium"],
        )
        self.status_label.pack(side=tk.LEFT, fill=tk.Y)

        # 快捷键提示
        shortcut_label = tk.Label(
            status_frame,
            text="Ctrl+1-5: 导航 | Ctrl+Q: 退出",
            font=FONTS["small"],
            fg=COLORS["text_hint"],
            bg=COLORS["bg_border"],
            anchor="center",
        )
        shortcut_label.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # 主题切换按钮
        self.theme_btn = tk.Button(
            status_frame,
            text="🌙" if self.theme == "light" else "☀️",
            font=("Segoe UI Symbol", 10),
            bg=COLORS["bg_border"],
            fg=COLORS["text_body"],
            relief="flat",
            cursor="hand2",
            command=self._toggle_theme,
            width=3,
        )
        self.theme_btn.pack(side=tk.RIGHT, padx=(0, PADDING["small"]))

        version_label = tk.Label(
            status_frame,
            text="版本 2.0",
            font=FONTS["small"],
            fg=COLORS["text_hint"],
            bg=COLORS["bg_border"],
            anchor="e",
            padx=PADDING["medium"],
        )
        version_label.pack(side=tk.RIGHT, fill=tk.Y)

    def _setup_keyboard_shortcuts(self):
        """设置键盘快捷键"""
        # 导航快捷键
        self.bind("<Control-1>", lambda e: self._on_nav_click(self._show_home, "home"))
        self.bind("<Control-2>", lambda e: self._on_nav_click(self._show_input, "input"))
        self.bind("<Control-3>", lambda e: self._on_nav_click(self._show_config, "config"))
        self.bind("<Control-4>", lambda e: self._on_nav_click(self._show_process, "process"))
        self.bind("<Control-5>", lambda e: self._on_nav_click(self._show_result, "result"))

        # 退出快捷键
        self.bind("<Control-q>", self._handle_exit_shortcut)
        self.bind("<Control-Q>", self._handle_exit_shortcut)

        # 主题切换
        self.bind("<Control-t>", lambda e: self._toggle_theme())
        self.bind("<Control-T>", lambda e: self._toggle_theme())

    def _register_navigation(self):
        """注册导航服务"""
        self.nav_service.register_frame("home", self._show_home)
        self.nav_service.register_frame("input", self._show_input)
        self.nav_service.register_frame("config", self._show_config)
        self.nav_service.register_frame("process", self._show_process)
        self.nav_service.register_frame("result", self._show_result)

    def _center_window(self):
        """窗口居中显示"""
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def _on_nav_click(self, command, nav_id):
        """导航按钮点击事件"""
        self.current_frame_id = nav_id
        self.nav_service.current_frame = nav_id
        self._update_nav_selection(nav_id)
        command()

    def _handle_exit_shortcut(self, event):
        """处理退出快捷键"""
        self._confirm_exit()
        return "break"

    def _update_nav_selection(self, active_id):
        """更新导航选中状态"""
        for nav_id, btn in self.nav_buttons.items():
            if nav_id == active_id:
                btn.configure(bg=COLORS["primary"], fg="white")
            else:
                btn.configure(bg=COLORS["bg_card"], fg=COLORS["text_body"])

    def _clear_content(self):
        """清空内容区域"""
        for widget in self.content_container.winfo_children():
            widget.destroy()

    def _show_home(self):
        """显示首页"""
        self._clear_content()
        self.current_frame = None
        self.current_frame_id = "home"

        # 欢迎标题
        title_label = tk.Label(
            self.content_container,
            text="欢迎使用税金底稿自动填报系统",
            font=FONTS["title"],
            fg=COLORS["text_title"],
            bg=COLORS["bg_card"],
        )
        title_label.pack(pady=PADDING["xlarge"])

        # 功能介绍
        intro_text = """
本系统帮助企业快速、准确地完成税务底稿填报工作。

【主要功能】
• 自动计算增值税、企业所得税、附加税、印花税、残保金
• 自动处理业务招待费、广告费、职工福利费等8项纳税调整
• 生成标准税务底稿Excel文件和详细的纳税调整报告

【数据文件】
• 财务数据Excel（.xlsx）：包含营业收入、利润总额、工资总额、
  销项税额、进项税额、各项费用等财务指标
• 税率配置（config/tax_config.json）：定义增值税率、所得税率、
  扣除比例等参数，支持在"参数配置"页面修改
• 底稿模板（templates/底稿模板.xlsx）：税务底稿输出模板

【计算流程】
1. 读取财务数据 → 自动清洗和字段映射
2. 计算增值税 → 销项税额 - 进项税额 = 应纳增值税额
3. 计算附加税 → 城建税(7%/5%/1%) + 教育费附加(3%) + 地方教育附加(2%)
4. 计算企业所得税 → 一般企业25% / 高新15% / 小微分档(2.5%/5%)
5. 计算纳税调整 → 业务招待费(60%与5‰孰低)、广告费(15%)等
6. 计算残保金 → (职工人数×1.5% - 实际残疾人数) × 年平均工资
7. 填充底稿模板 → 生成Excel底稿和调整报告

【使用步骤】
1. 点击"文件输入"上传财务数据Excel
2. 点击"参数配置"设置税率等参数（可选）
3. 点击"计算处理"开始自动计算
4. 点击"结果查看"查看和导出结果

【快捷键】
Ctrl+1~5 - 快速导航  |  Ctrl+T - 切换主题  |  Ctrl+Q - 退出系统
        """

        intro_label = tk.Label(
            self.content_container,
            text=intro_text,
            font=FONTS["body"],
            fg=COLORS["text_body"],
            bg=COLORS["bg_card"],
            justify=tk.LEFT,
            anchor="nw",
        )
        intro_label.pack(fill=tk.BOTH, expand=True, padx=PADDING["large"])

        # 快速开始按钮
        start_btn = tk.Button(
            self.content_container,
            text="快速开始",
            font=FONTS["heading"],
            bg=COLORS["primary"],
            fg="white",
            relief="flat",
            cursor="hand2",
            padx=40,
            pady=15,
            command=lambda: self._on_nav_click(self._show_input, "input"),
        )
        start_btn.pack(pady=PADDING["xlarge"])

        self.status_label.config(text="就绪 - 点击快速开始使用系统")

    def _show_input(self):
        """显示输入页面"""
        from gui.frames.input_frame import InputFrame

        self._clear_content()
        self.frames["input"] = InputFrame(self.content_container, self)
        self.frames["input"].pack(fill=tk.BOTH, expand=True)
        self.current_frame = self.frames["input"]
        self.current_frame_id = "input"
        self.status_label.config(text="文件输入：选择包含营业收入、利润总额、工资总额等指标的财务数据Excel（.xlsx）")

    def _show_config(self):
        """显示配置页面"""
        from gui.frames.config_frame import ConfigFrame

        self._clear_content()
        self.frames["config"] = ConfigFrame(self.content_container, self)
        self.frames["config"].pack(fill=tk.BOTH, expand=True)
        self.current_frame = self.frames["config"]
        self.current_frame_id = "config"
        self.status_label.config(text="参数配置：修改增值税率、所得税率、城建税率、各项扣除比例（默认使用config/tax_config.json）")

    def _show_process(self):
        """显示处理页面"""
        from gui.frames.process_frame import ProcessFrame

        self._clear_content()
        self.frames["process"] = ProcessFrame(self.content_container, self)
        self.frames["process"].pack(fill=tk.BOTH, expand=True)
        self.current_frame = self.frames["process"]
        self.current_frame_id = "process"
        self.status_label.config(text="计算处理：自动执行增值税→附加税→企业所得税→纳税调整→残保金→底稿生成")

    def _show_result(self):
        """显示结果页面"""
        from gui.frames.result_frame import ResultFrame

        self._clear_content()
        self.frames["result"] = ResultFrame(self.content_container, self)
        self.frames["result"].pack(fill=tk.BOTH, expand=True)
        self.frames["result"].refresh_from_manager()
        self.current_frame = self.frames["result"]
        self.current_frame_id = "result"
        self.status_label.config(text="结果查看：查看税金汇总、纳税调整明细，导出底稿Excel和运行追踪报告")

    def _toggle_theme(self):
        """切换主题"""
        if self.theme == "light":
            self.theme = "dark"
            self._apply_theme("dark")
        else:
            self.theme = "light"
            self._apply_theme("light")

    def _apply_theme(self, theme_name: str):
        """应用主题"""
        if theme_name == "dark":
            COLORS["bg_main"] = "#1F2937"
            COLORS["bg_card"] = "#374151"
            COLORS["bg_border"] = "#4B5563"
            COLORS["text_title"] = "#F9FAFB"
            COLORS["text_body"] = "#E5E7EB"
            COLORS["text_hint"] = "#9CA3AF"
        else:
            COLORS["bg_main"] = "#F3F4F6"
            COLORS["bg_card"] = "#FFFFFF"
            COLORS["bg_border"] = "#D1D5DB"
            COLORS["text_title"] = "#111827"
            COLORS["text_body"] = "#374151"
            COLORS["text_hint"] = "#6B7280"

        self.configure(bg=COLORS["bg_main"])
        if hasattr(self, "theme_btn"):
            self.theme_btn.configure(
                text="🌙" if self.theme == "light" else "☀️",
                bg=COLORS["bg_border"],
                fg=COLORS["text_body"],
            )

        # 更新主题按钮图标
        for widget in self.winfo_children():
            self._update_widget_theme(widget)

        # 重新加载当前页面
        if self.current_frame and hasattr(self.current_frame, "refresh_theme"):
            self.current_frame.refresh_theme()

    def _update_widget_theme(self, widget):
        """递归更新组件主题"""
        try:
            widget_bg = widget.cget("bg")
            if widget_bg in ["#F3F4F6", "#1F2937"]:
                widget.configure(bg=COLORS["bg_main"])
            elif widget_bg in ["#FFFFFF", "#374151"]:
                widget.configure(bg=COLORS["bg_card"])
        except Exception:
            pass

        for child in widget.winfo_children():
            self._update_widget_theme(child)

    def _confirm_exit(self):
        """确认退出"""
        from tkinter import messagebox
        if messagebox.askyesno("确认退出", "确定要退出系统吗？"):
            self.destroy()

    def update_status(self, message):
        """更新状态栏信息"""
        self.status_label.config(text=message)
        self.update_idletasks()

    def resize_event(self, event):
        """响应窗口大小变化（响应式布局）"""
        width = event.width
        height = event.height

        # 调整字体大小
        if width < 800:
            new_size = 10
        elif width < 1000:
            new_size = 11
        else:
            new_size = 12

        # 可以在这里添加更多响应式调整逻辑
        # 注意：需要避免频繁触发


def main():
    """主函数"""
    app = TaxApplication()
    app.mainloop()


if __name__ == "__main__":
    main()
