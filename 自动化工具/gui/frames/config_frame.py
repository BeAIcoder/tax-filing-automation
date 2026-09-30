#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置页面 - 重构版
实现税率配置和参数设置

特性：
- 使用新组件库（ThemedCard, ThemedButton）
- 支持主题刷新
- 集成数据管理服务
"""

import tkinter as tk
from tkinter import ttk, messagebox
import json
import os

from gui.styles import COLORS, FONTS, PADDING
from gui.components import ThemedButton, ThemedCard


class ConfigFrame(tk.Frame):
    """配置页面（重构版）"""

    def __init__(self, parent, app):
        super().__init__(parent, bg=COLORS["bg_card"])
        self.app = app
        self.config_data = {}
        self._create_ui()
        self._load_config()

    def _create_ui(self):
        """创建界面"""
        # 标题
        title_label = tk.Label(
            self,
            text="参数配置",
            font=FONTS["title"],
            fg=COLORS["text_title"],
            bg=COLORS["bg_card"],
        )
        title_label.pack(pady=PADDING["large"])

        # 内容容器
        content_frame = tk.Frame(self, bg=COLORS["bg_card"])
        content_frame.pack(fill=tk.BOTH, expand=True, padx=PADDING["large"])

        # 企业信息配置卡片
        company_card = ThemedCard(content_frame, title="企业信息")
        company_card.pack(fill=tk.X, pady=(0, PADDING["medium"]))

        company_content = company_card.get_content_frame()

        # 企业类型
        type_frame = tk.Frame(company_content, bg=COLORS["bg_card"])
        type_frame.pack(fill=tk.X, pady=PADDING["small"])

        tk.Label(
            type_frame, text="企业类型:", font=FONTS["body"], bg=COLORS["bg_card"]
        ).pack(side=tk.LEFT)

        self.company_type_var = tk.StringVar(value="一般企业")
        type_combo = ttk.Combobox(
            type_frame,
            textvariable=self.company_type_var,
            values=["一般企业", "小微企业"],
            state="readonly",
            width=20,
        )
        type_combo.pack(side=tk.LEFT, padx=PADDING["medium"])

        # 所在地区
        region_frame = tk.Frame(company_content, bg=COLORS["bg_card"])
        region_frame.pack(fill=tk.X, pady=PADDING["small"])

        tk.Label(
            region_frame, text="所在地区:", font=FONTS["body"], bg=COLORS["bg_card"]
        ).pack(side=tk.LEFT)

        self.region_var = tk.StringVar(value="市区")
        region_combo = ttk.Combobox(
            region_frame,
            textvariable=self.region_var,
            values=["市区", "县镇", "其他"],
            state="readonly",
            width=20,
        )
        region_combo.pack(side=tk.LEFT, padx=PADDING["medium"])

        # 税率配置卡片
        tax_card = ThemedCard(content_frame, title="税率配置")
        tax_card.pack(fill=tk.BOTH, expand=True, pady=(0, PADDING["medium"]))

        tax_content = tax_card.get_content_frame()

        # 创建表格
        columns = ("项目", "税率/比例", "备注")
        self.tax_tree = ttk.Treeview(
            tax_content, columns=columns, show="headings", height=10
        )

        for col in columns:
            self.tax_tree.heading(col, text=col)
            self.tax_tree.column(col, width=150 if col != "备注" else 200)

        # 滚动条
        scrollbar = ttk.Scrollbar(
            tax_content, orient="vertical", command=self.tax_tree.yview
        )
        self.tax_tree.configure(yscrollcommand=scrollbar.set)

        self.tax_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 绑定双击编辑事件
        self.tax_tree.bind("<Double-1>", self._edit_rate)

        # 说明文字
        note_label = tk.Label(
            content_frame,
            text="提示：双击表格中的税率/比例列可进行编辑",
            font=FONTS["small"],
            fg=COLORS["text_hint"],
            bg=COLORS["bg_card"],
        )
        note_label.pack(pady=PADDING["medium"])

        # 按钮区域
        button_frame = tk.Frame(content_frame, bg=COLORS["bg_card"])
        button_frame.pack(fill=tk.X)

        # 重置按钮
        reset_btn = ThemedButton(
            button_frame,
            text="重置默认",
            command=self._reset_config,
            button_type="secondary",
            size="small"
        )
        reset_btn.pack(side=tk.LEFT)

        # 上一步按钮
        prev_btn = ThemedButton(
            button_frame,
            text="上一步",
            command=lambda: self.app._on_nav_click(self.app._show_input, "input"),
            button_type="secondary",
            size="small"
        )
        prev_btn.pack(side=tk.RIGHT, padx=(0, PADDING["medium"]))

        # 下一步按钮
        next_btn = ThemedButton(
            button_frame,
            text="下一步：开始计算",
            command=self._next_step,
            button_type="primary",
            size="large"
        )
        next_btn.pack(side=tk.RIGHT)

    def _load_config(self):
        """加载配置文件"""
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "config",
            "tax_config.json",
        )

        try:
            with open(config_path, "r", encoding="utf-8") as f:
                self.config_data = json.load(f)

            self._populate_table()

        except Exception as e:
            messagebox.showerror("错误", f"无法加载配置文件:\n{str(e)}")

    _RATE_DISPLAY_MAP = [
        ("增值税（一般纳税人）", ("tax_rates", "vat", "rates", "general"), "标准税率"),
        ("增值税（小规模纳税人）", ("tax_rates", "vat", "rates", "simplified"), "征收率"),
        ("企业所得税（一般企业）", ("tax_rates", "income_tax", "rates", "standard"), "标准税率"),
        ("企业所得税（小微≤100万）", ("tax_rates", "income_tax", "rates", "small_micro", "tier1", "rate"), "实际税负"),
        ("企业所得税（小微100-300万）", ("tax_rates", "income_tax", "rates", "small_micro", "tier2", "rate"), "实际税负"),
        ("城市维护建设税（市区）", ("tax_rates", "surcharges", "rates", "urban_construction", "city"), "增值税额×该率"),
        ("城市维护建设税（县镇）", ("tax_rates", "surcharges", "rates", "urban_construction", "county"), "增值税额×该率"),
        ("城市维护建设税（其他）", ("tax_rates", "surcharges", "rates", "urban_construction", "town"), "增值税额×该率"),
        ("教育费附加", ("tax_rates", "surcharges", "rates", "education_surcharge"), "增值税额×该率"),
        ("地方教育附加", ("tax_rates", "surcharges", "rates", "local_education_surcharge"), "增值税额×该率"),
        ("业务招待费扣除比例 1", ("deduction_limits", "limits", "entertainment_expense", "rate1"), "实际发生额×该比例"),
        ("业务招待费扣除比例 2", ("deduction_limits", "limits", "entertainment_expense", "rate2"), "营业收入×该比例"),
        ("广告费扣除比例", ("deduction_limits", "limits", "advertising_expense", "rate"), "营业收入×该比例"),
        ("职工福利费扣除比例", ("deduction_limits", "limits", "welfare_expense", "rate"), "工资总额×该比例"),
        ("工会经费扣除比例", ("deduction_limits", "limits", "union_expense", "rate"), "工资总额×该比例"),
        ("职工教育经费扣除比例", ("deduction_limits", "limits", "education_expense", "rate"), "工资总额×该比例"),
        ("捐赠支出扣除比例", ("deduction_limits", "limits", "donation_expense", "rate"), "利润总额×该比例"),
        ("研发费用加计扣除", ("deduction_limits", "limits", "rd_deduction", "rate"), "实际发生额×该比例"),
        ("印花税 - 购销合同", ("tax_rates", "stamp_duty", "rates", "purchase_sale"), "合同金额×该率"),
        ("印花税 - 加工承揽合同", ("tax_rates", "stamp_duty", "rates", "processing"), "合同金额×该率"),
        ("印花税 - 建设工程合同", ("tax_rates", "stamp_duty", "rates", "construction"), "合同金额×该率"),
        ("印花税 - 财产租赁合同", ("tax_rates", "stamp_duty", "rates", "lease"), "合同金额×该率"),
        ("印花税 - 借款合同", ("tax_rates", "stamp_duty", "rates", "loan"), "借款金额×该率"),
    ]

    def _resolve_config_value(self, path_tuple):
        node = self.config_data
        for key in path_tuple:
            node = node[key]
        return node

    @staticmethod
    def _format_rate(rate_value):
        if rate_value >= 1:
            return f"{rate_value:.0%}"
        if rate_value >= 0.01:
            return f"{rate_value:.2%}"
        if rate_value >= 0.001:
            return f"{rate_value:.3%}"
        return f"{rate_value:.4%}"

    def _populate_table(self):
        for item in self.tax_tree.get_children():
            self.tax_tree.delete(item)

        for label, path_tuple, note in self._RATE_DISPLAY_MAP:
            try:
                rate_value = self._resolve_config_value(path_tuple)
                display = self._format_rate(rate_value)
            except (KeyError, TypeError):
                display = "—"
            self.tax_tree.insert("", "end", values=(label, display, note))

        self.tax_tree.insert("", "end", values=("残保金 - 征收比例", "1.5%", "职工人数×1.5%"))
        self.tax_tree.insert("", "end", values=("残保金 - 小微企业优惠", "免征", "30 人以下企业"))

    def _edit_rate(self, event):
        """编辑税率"""
        item = self.tax_tree.selection()
        if not item:
            return

        item = item[0]
        column = self.tax_tree.identify_column(event.x)

        # 只允许编辑第二列（税率/比例）
        if column != "#2":
            return

        # 获取当前值
        values = self.tax_tree.item(item, "values")
        current_value = values[1]

        # 创建编辑对话框
        dialog = tk.Toplevel(self)
        dialog.title("编辑税率")
        dialog.geometry("300x150")
        dialog.transient(self)
        dialog.grab_set()

        # 输入框
        tk.Label(dialog, text=f"编辑: {values[0]}", font=FONTS["heading"]).pack(pady=10)

        entry_var = tk.StringVar(value=current_value)
        entry = tk.Entry(dialog, textvariable=entry_var, font=FONTS["body"], width=30)
        entry.pack(pady=10)
        entry.select_range(0, tk.END)
        entry.focus()

        def save():
            new_value = entry_var.get()
            self.tax_tree.item(item, values=(values[0], new_value, values[2]))
            dialog.destroy()

        # 按钮
        btn_frame = tk.Frame(dialog)
        btn_frame.pack(pady=10)

        tk.Button(btn_frame, text="取消", command=dialog.destroy, padx=15).pack(
            side=tk.LEFT, padx=5
        )
        tk.Button(
            btn_frame,
            text="确定",
            command=save,
            padx=15,
            bg=COLORS["primary"],
            fg="white",
        ).pack(side=tk.LEFT, padx=5)

    def _reset_config(self):
        """重置为默认配置"""
        if messagebox.askyesno("确认", "确定要重置为默认配置吗？"):
            self._populate_table()
            self.company_type_var.set("一般企业")
            self.region_var.set("市区")

    def _next_step(self):
        """进入下一步"""
        # 保存配置
        self.app.data_manager.set('company_type', self.company_type_var.get())
        self.app.data_manager.set('region', self.region_var.get())

        # 保存税率配置到表格数据
        tax_config = {}
        for item in self.tax_tree.get_children():
            values = self.tax_tree.item(item, "values")
            tax_config[values[0]] = values[1]

        self.app.data_manager.set('tax_config', tax_config)

        self.app._on_nav_click(self.app._show_process, "process")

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