#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GUI 交互流程烟测
"""

import time
from pathlib import Path

from openpyxl import Workbook

from gui.app import TaxApplication
from main import ensure_default_template


def _build_input_workbook(file_path: Path) -> Path:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "基础数据"
    sheet.append(["数据项", "金额（元）"])
    sheet.append(["营业收入", 800_000])
    sheet.append(["营业成本", 500_000])
    sheet.append(["利润总额", 300_000])
    sheet.append(["工资总额", 100_000])
    sheet.append(["业务招待费", 6_000])
    sheet.append(["广告费", 20_000])
    sheet.append(["职工福利费", 12_000])
    sheet.append(["工会经费", 2_000])
    sheet.append(["职工教育经费", 4_000])
    sheet.append(["捐赠支出", 5_000])
    sheet.append(["研发费用", 15_000])
    sheet.append(["增值税进项", 15_000])
    sheet.append(["增值税销项", 40_000])
    workbook.save(file_path)
    workbook.close()
    return file_path


def test_gui_process_flow_runs_workflow_and_navigates_to_result(tmp_path, monkeypatch):
    """GUI 处理页应能执行真实工作流并自动跳转到结果页"""
    from tkinter import messagebox

    monkeypatch.setattr(messagebox, "showinfo", lambda *args, **kwargs: None)
    monkeypatch.setattr(messagebox, "showwarning", lambda *args, **kwargs: None)
    monkeypatch.setattr(messagebox, "showerror", lambda *args, **kwargs: None)
    monkeypatch.setattr(messagebox, "askyesno", lambda *args, **kwargs: True)

    data_file = _build_input_workbook(tmp_path / "financial_data.xlsx")
    template_file = ensure_default_template(tmp_path / "template.xlsx")
    output_dir = tmp_path / "outputs"

    app = TaxApplication()
    app.withdraw()

    try:
        app.data_manager.set("input_file", str(data_file))
        app.data_manager.set("template_file", str(template_file))
        app.data_manager.set("output_dir", str(output_dir))
        app.data_manager.set("company_type", "一般企业")
        app.data_manager.set("region", "市区")
        app.data_manager.set("tax_config", {})

        app._show_process()
        process_frame = app.frames["process"]
        process_frame._start_process()

        deadline = time.time() + 15
        while time.time() < deadline:
            app.update()
            if app.current_frame_id == "result":
                break
            time.sleep(0.02)

        assert app.current_frame_id == "result"
        assert process_frame.process_completed is True

        result_frame = app.frames["result"]
        output_files = app.data_manager.get("output_files")
        tax_summary = app.data_manager.get("tax_summary")

        assert len(output_files) == 2
        assert len(result_frame.output_files) == 2
        assert tax_summary["total"] > 0
        assert result_frame.tax_summary["total"] > 0

        for file_info in output_files:
            assert Path(file_info["path"]).exists()
    finally:
        app.destroy()


def test_result_frame_displays_advertising_review_from_data_manager(monkeypatch):
    """结果页应展示广告合同人工复核预警"""
    from tkinter import messagebox

    monkeypatch.setattr(messagebox, "showinfo", lambda *args, **kwargs: None)
    monkeypatch.setattr(messagebox, "showwarning", lambda *args, **kwargs: None)
    monkeypatch.setattr(messagebox, "showerror", lambda *args, **kwargs: None)
    monkeypatch.setattr(messagebox, "askyesno", lambda *args, **kwargs: True)

    app = TaxApplication()
    app.withdraw()

    try:
        app.data_manager.set(
            "tax_summary",
            {
                "vat": 100.0,
                "surcharge": 10.0,
                "income_tax": 20.0,
                "stamp_duty": 0.0,
                "dpf": 0.0,
                "total": 130.0,
            },
        )
        app.data_manager.set(
            "financial_data",
            {
                "advertising_review": {
                    "contract_candidate_count": 1,
                    "contract_candidate_total": 9999.0,
                    "booked_expense_amount": 1500.0,
                    "difference_amount": 8499.0,
                    "contracts": [
                        {
                            "approval_date": "2026-02-10",
                            "company_name": "样本项目",
                            "vendor_name": "样本广告供应商",
                            "expense_item": "美陈费",
                            "contract_amount": 9999.0,
                            "warning": "未计提/未摊销/未到票，暂不并入广告费",
                        }
                    ],
                }
            },
        )

        app._show_result()
        result_frame = app.frames["result"]

        assert "合同台账候选 1 笔" in result_frame.review_summary_var.get()
        assert len(result_frame.review_tree.get_children()) == 1
    finally:
        app.destroy()
