#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
结果页面
显示处理结果和输出文件列表
"""

import os

import tkinter as tk
from tkinter import messagebox, ttk

from gui.styles import COLORS, FONTS, PADDING
from utils.helpers import open_path


class ResultFrame(tk.Frame):
    """结果展示页面"""

    def __init__(self, parent, app):
        super().__init__(parent, bg=COLORS["bg_card"])
        self.app = app
        self.output_files = []
        self.tax_summary = {}
        self.advertising_review = {}
        self._create_ui()
        self.refresh_from_manager()

    def _create_ui(self):
        """创建界面"""
        title_label = tk.Label(
            self,
            text="处理结果",
            font=FONTS["title"],
            fg=COLORS["text_title"],
            bg=COLORS["bg_card"],
        )
        title_label.pack(pady=PADDING["large"])

        summary_frame = tk.LabelFrame(
            self,
            text="税金汇总",
            font=FONTS["heading"],
            fg=COLORS["text_body"],
            bg=COLORS["bg_card"],
            padx=PADDING["large"],
            pady=PADDING["large"],
        )
        summary_frame.pack(fill=tk.X, padx=PADDING["large"], pady=PADDING["medium"])

        self.tax_cards = {}
        card_types = [
            ("增值税", "vat"),
            ("附加税", "surcharge"),
            ("企业所得税", "income_tax"),
            ("印花税", "stamp_duty"),
            ("残保金", "dpf"),
            ("税金合计", "total"),
        ]

        cards_frame = tk.Frame(summary_frame, bg=COLORS["bg_card"])
        cards_frame.pack(fill=tk.X)

        for i, (label, key) in enumerate(card_types):
            card = self._create_tax_card(cards_frame, label, key)
            card.grid(
                row=0,
                column=i,
                padx=PADDING["medium"],
                pady=PADDING["medium"],
                sticky="nsew",
            )
            cards_frame.columnconfigure(i, weight=1)

        review_frame = tk.LabelFrame(
            self,
            text="广告合同预警（人工复核）",
            font=FONTS["heading"],
            fg=COLORS["text_body"],
            bg=COLORS["bg_card"],
            padx=PADDING["large"],
            pady=PADDING["large"],
        )
        review_frame.pack(
            fill=tk.BOTH, padx=PADDING["large"], pady=PADDING["medium"]
        )

        self.review_summary_var = tk.StringVar(
            value="未发现需要人工复核的广告合同预警。"
        )
        review_summary_label = tk.Label(
            review_frame,
            textvariable=self.review_summary_var,
            font=FONTS["body"],
            fg=COLORS["warning"],
            bg=COLORS["bg_card"],
            justify=tk.LEFT,
            anchor="w",
            wraplength=1100,
        )
        review_summary_label.pack(fill=tk.X, pady=(0, PADDING["medium"]))

        review_columns = ("审批日期", "成本公司", "供应商", "费用项", "合同金额", "预警说明")
        self.review_tree = ttk.Treeview(
            review_frame, columns=review_columns, show="headings", height=5
        )
        for column in review_columns:
            self.review_tree.heading(column, text=column)
            if column == "预警说明":
                width = 260
            elif column in {"成本公司", "供应商"}:
                width = 170
            elif column == "费用项":
                width = 120
            elif column == "合同金额":
                width = 100
            else:
                width = 110
            self.review_tree.column(column, width=width)

        review_scrollbar = ttk.Scrollbar(
            review_frame, orient="vertical", command=self.review_tree.yview
        )
        self.review_tree.configure(yscrollcommand=review_scrollbar.set)
        self.review_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        review_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        files_frame = tk.LabelFrame(
            self,
            text="输出文件",
            font=FONTS["heading"],
            fg=COLORS["text_body"],
            bg=COLORS["bg_card"],
            padx=PADDING["large"],
            pady=PADDING["large"],
        )
        files_frame.pack(
            fill=tk.BOTH, expand=True, padx=PADDING["large"], pady=PADDING["medium"]
        )

        columns = ("文件名", "类型", "大小", "路径")
        self.file_tree = ttk.Treeview(
            files_frame, columns=columns, show="headings", height=8
        )

        for col in columns:
            self.file_tree.heading(col, text=col)
            self.file_tree.column(col, width=150 if col != "路径" else 300)

        scrollbar = ttk.Scrollbar(
            files_frame, orient="vertical", command=self.file_tree.yview
        )
        self.file_tree.configure(yscrollcommand=scrollbar.set)

        self.file_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.file_tree.bind("<Double-1>", self._open_file)

        button_frame = tk.Frame(self, bg=COLORS["bg_card"])
        button_frame.pack(fill=tk.X, padx=PADDING["large"], pady=PADDING["large"])

        prev_btn = tk.Button(
            button_frame,
            text="上一步",
            font=FONTS["body"],
            bg=COLORS["bg_card"],
            fg=COLORS["text_body"],
            relief="solid",
            cursor="hand2",
            padx=15,
            pady=8,
            command=lambda: self.app._on_nav_click(self.app._show_process, "process"),
        )
        prev_btn.pack(side=tk.LEFT)

        refresh_btn = tk.Button(
            button_frame,
            text="刷新",
            font=FONTS["body"],
            bg=COLORS["bg_card"],
            fg=COLORS["primary"],
            relief="solid",
            cursor="hand2",
            padx=15,
            pady=8,
            command=self._refresh_results,
        )
        refresh_btn.pack(side=tk.LEFT, padx=PADDING["medium"])

        open_dir_btn = tk.Button(
            button_frame,
            text="打开输出目录",
            font=FONTS["body"],
            bg=COLORS["primary"],
            fg="white",
            relief="flat",
            cursor="hand2",
            padx=20,
            pady=8,
            command=self._open_output_dir,
        )
        open_dir_btn.pack(side=tk.RIGHT, padx=PADDING["medium"])

        restart_btn = tk.Button(
            button_frame,
            text="重新处理",
            font=FONTS["heading"],
            bg=COLORS["success"],
            fg="white",
            relief="flat",
            cursor="hand2",
            padx=25,
            pady=10,
            command=self._restart_process,
        )
        restart_btn.pack(side=tk.RIGHT)

    def _create_tax_card(self, parent, label, key):
        """创建税金卡片"""
        card = tk.Frame(parent, bg=COLORS["bg_card"], relief="solid", borderwidth=1)

        label_widget = tk.Label(
            card,
            text=label,
            font=FONTS["body"],
            fg=COLORS["text_body"],
            bg=COLORS["bg_card"],
        )
        label_widget.pack(pady=(PADDING["medium"], PADDING["small"]))

        amount_var = tk.StringVar(value="¥0.00")
        amount_widget = tk.Label(
            card,
            textvariable=amount_var,
            font=(FONTS["body"][0], 16, "bold"),
            fg=COLORS["primary"] if key != "total" else COLORS["success"],
            bg=COLORS["bg_card"],
        )
        amount_widget.pack(pady=PADDING["small"])

        self.tax_cards[key] = {
            "frame": card,
            "label": label_widget,
            "amount": amount_var,
        }
        return card

    def refresh_from_manager(self):
        """从数据管理器刷新结果"""
        tax_summary = self.app.data_manager.get("tax_summary", {}) or {}
        output_files = self.app.data_manager.get("output_files", []) or []
        financial_data = self.app.data_manager.get("financial_data", {}) or {}
        advertising_review = financial_data.get("advertising_review", {}) or {}

        if not tax_summary:
            tax_results = self.app.data_manager.get("tax_results", {}) or {}
            if tax_results:
                from main import summarize_tax_results

                tax_summary = summarize_tax_results(tax_results)

        self.display_results(tax_summary, output_files, advertising_review)

    def display_results(self, tax_data=None, files=None, advertising_review=None):
        """显示处理结果"""
        if tax_data is not None:
            self.tax_summary = tax_data
            for key in [
                "vat",
                "surcharge",
                "income_tax",
                "stamp_duty",
                "dpf",
                "total",
            ]:
                self.tax_cards[key]["amount"].set(f"¥{float(tax_data.get(key, 0)):,.2f}")

        if files is not None:
            self.output_files = files
            self._update_file_list()

        if advertising_review is not None:
            self.advertising_review = advertising_review
            self._update_advertising_review()

    def _update_file_list(self):
        """更新文件列表显示"""
        for item in self.file_tree.get_children():
            self.file_tree.delete(item)

        for file_info in self.output_files:
            self.file_tree.insert(
                "",
                "end",
                values=(
                    file_info.get("name", "未知"),
                    file_info.get("type", "未知"),
                    file_info.get("size", "-"),
                    file_info.get("path", "未知"),
                ),
            )

    def _update_advertising_review(self):
        """更新广告合同预警显示"""
        for item in self.review_tree.get_children():
            self.review_tree.delete(item)

        contracts = self.advertising_review.get("contracts", []) or []
        if not contracts:
            self.review_summary_var.set("未发现需要人工复核的广告合同预警。")
            return

        contract_count = self.advertising_review.get(
            "contract_candidate_count", len(contracts)
        )
        contract_total = float(
            self.advertising_review.get("contract_candidate_total", 0) or 0
        )
        booked_amount = float(
            self.advertising_review.get("booked_expense_amount", 0) or 0
        )
        difference_amount = float(
            self.advertising_review.get("difference_amount", 0) or 0
        )
        self.review_summary_var.set(
            "合同台账候选 {count} 笔，合同总额 RMB {total:,.2f}；"
            "当前账内广告费口径 RMB {booked:,.2f}，差额 RMB {difference:,.2f}。"
            "该信息仅用于人工复核，不直接影响税额。".format(
                count=contract_count,
                total=contract_total,
                booked=booked_amount,
                difference=difference_amount,
            )
        )

        for contract in contracts:
            self.review_tree.insert(
                "",
                "end",
                values=(
                    contract.get("approval_date", "-"),
                    contract.get("company_name", "-"),
                    contract.get("vendor_name", "-"),
                    contract.get("expense_item", "-"),
                    f"RMB {float(contract.get('contract_amount', 0) or 0):,.2f}",
                    contract.get("warning", "待人工复核"),
                ),
            )

    def _open_file(self, event):
        """打开选中的文件"""
        selection = self.file_tree.selection()
        if not selection:
            return

        item = self.file_tree.item(selection[0])
        file_path = item["values"][3]

        if os.path.exists(file_path):
            if not open_path(file_path):
                messagebox.showerror("错误", f"无法打开文件:\n{file_path}")
        else:
            messagebox.showerror("错误", f"文件不存在:\n{file_path}")

    def _resolve_output_dir(self):
        """获取输出目录"""
        output_dir = self.app.data_manager.get("output_dir")
        if output_dir:
            return output_dir

        stored_files = self.app.data_manager.get("output_files", []) or []
        if stored_files:
            first_path = stored_files[0].get("path")
            if first_path:
                return os.path.dirname(first_path)

        return os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
            "生成的底稿",
        )

    def _open_output_dir(self):
        """打开输出目录"""
        output_dir = self._resolve_output_dir()
        if output_dir and os.path.exists(output_dir):
            if not open_path(output_dir):
                messagebox.showerror("错误", f"无法打开目录:\n{output_dir}")
        else:
            messagebox.showinfo("提示", "输出目录不存在")

    def _refresh_results(self):
        """刷新结果"""
        output_dir = self._resolve_output_dir()
        if not os.path.exists(output_dir):
            messagebox.showwarning("警告", "输出目录不存在")
            return

        files = []
        for filename in sorted(os.listdir(output_dir)):
            if filename.endswith((".xlsx", ".txt")):
                file_path = os.path.join(output_dir, filename)
                files.append(
                    {
                        "name": filename,
                        "type": "Excel" if filename.endswith(".xlsx") else "文本",
                        "size": self._format_size(os.path.getsize(file_path)),
                        "path": file_path,
                    }
                )

        self.app.data_manager.set("output_dir", output_dir)
        self.app.data_manager.set("output_files", files)
        self.display_results(self.tax_summary, files, self.advertising_review)
        messagebox.showinfo("刷新完成", f"找到 {len(files)} 个输出文件")

    def _format_size(self, size_bytes):
        """格式化文件大小"""
        for unit in ["B", "KB", "MB", "GB"]:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.1f} TB"

    def _restart_process(self):
        """重新处理"""
        if messagebox.askyesno("确认", "确定要重新开始处理吗？\n当前结果将被覆盖。"):
            self.app._on_nav_click(self.app._show_input, "input")

    def refresh_theme(self):
        """刷新主题"""
        self.configure(bg=COLORS["bg_card"])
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
