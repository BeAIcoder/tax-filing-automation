#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主程序辅助函数测试
"""

import json
from pathlib import Path

import pytest
from openpyxl import Workbook

from core.config_manager import ConfigManager
from core.exceptions import ValidationError
from main import (
    calculate_adjustments,
    calculate_taxes,
    ensure_default_template,
    load_financial_data,
    run_tax_workflow,
    validate_file_path,
)


def _build_config_manager() -> ConfigManager:
    config_path = Path(__file__).resolve().parents[1] / "config" / "tax_config.json"
    return ConfigManager(str(config_path))


def _build_input_workbook(file_path: Path) -> Path:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "基础数据"
    sheet.append(["数据项", "金额（元）"])
    sheet.append(["营业收入", 1_000_000])
    sheet.append(["营业成本", 700_000])
    sheet.append(["利润总额", 300_000])
    sheet.append(["工资总额", 120_000])
    sheet.append(["业务招待费", 10_000])
    sheet.append(["广告费", 30_000])
    sheet.append(["职工福利费", 15_000])
    sheet.append(["工会经费", 3_000])
    sheet.append(["职工教育经费", 5_000])
    sheet.append(["捐赠支出", 8_000])
    sheet.append(["研发费用", 20_000])
    sheet.append(["增值税进项", 20_000])
    sheet.append(["增值税销项", 50_000])
    workbook.save(file_path)
    workbook.close()
    return file_path


def _build_legacy_input_workbook(file_path: Path) -> Path:
    workbook = Workbook()

    tax_sheet = workbook.active
    tax_sheet.title = "税金计提表-样本"
    tax_sheet.append(["样本税金计提表"])
    tax_sheet.append([None, "样本2月"])
    tax_sheet.append(["销项税额", 8000])
    tax_sheet.append(["进项税额", 1000])
    tax_sheet.append(["进项税额转出", 0])
    tax_sheet.append(["上期留抵税额", 500])
    tax_sheet.append(["应交增值税", 7000])

    trial_sheet = workbook.create_sheet("样本02月")
    trial_sheet.append(["说明"])
    trial_sheet.append(["余额表"])
    trial_sheet.append(["科目编码", "科目名称", "核算账簿", "期初余额", None, "本期发生", None, "本年累计", None, "期末余额", None])
    trial_sheet.append([None, None, None, "方向", "本币金额", "借方本币", "贷方本币", "借方本币", "贷方本币", "方向", "本币金额"])
    trial_sheet.append(["6001", "主营业务收入", "样本项目", "平", None, None, 100000, 0, 100000, "贷", 100000])
    trial_sheet.append(["6051", "其他业务收入", "样本项目", "平", None, None, 5000, 0, 5000, "贷", 5000])
    trial_sheet.append(["6401", "主营业务成本", "样本项目", "平", None, 30000, None, 30000, 0, "借", 30000])
    trial_sheet.append(["6601", "销售费用", "样本项目", "平", None, 10000, None, 10000, 0, "借", 10000])
    trial_sheet.append(["6602", "管理费用", "样本项目", "平", None, 5000, None, 5000, 0, "借", 5000])
    trial_sheet.append(["6603", "财务费用", "样本项目", "平", None, 2000, None, 2000, 0, "借", 2000])
    trial_sheet.append(["6601010102", "销售费用_职工薪酬_工资_员工工资", "样本项目", "平", None, 30000, None, 30000, 0, "借", 30000])
    trial_sheet.append(["6601010599", "销售费用_职工薪酬_职工福利_其他福利费", "样本项目", "平", None, 2000, None, 2000, 0, "借", 2000])
    trial_sheet.append(["66020106", "管理费用_职工薪酬_工会经费", "样本项目", "平", None, 600, None, 600, 0, "借", 600])
    trial_sheet.append(["4103", "本年利润", "样本项目", "贷", 0, None, None, None, 58000, "贷", 58000])

    invoice_sheet = workbook.create_sheet("按税率（征收率）统计")
    invoice_sheet.append(["标题"])
    invoice_sheet.append(["纳税人识别号：", "123"])
    invoice_sheet.append(["纳税人名称：", "样本公司"])
    invoice_sheet.append(["查询月份：", "2026年02月-2026年02月"])
    invoice_sheet.append(["序号", "发票种类", "税率/征收率", "开具蓝字发票金额", "开具蓝字发票税额", "作废蓝字发票金额", "作废蓝字发票税额", "开具红字发票金额", "开具红字发票税额", "作废红字发票金额", "作废红字发票税额", "实际开具发票金额", "实际开具发票税额"])
    invoice_sheet.append(["1", "合计", None, None, None, None, None, None, None, None, None, 113000, 8000])

    workbook.save(file_path)
    workbook.close()
    return file_path


def _build_legacy_adjustment_workbook(file_path: Path) -> Path:
    workbook = Workbook()

    target_sheet = workbook.active
    target_sheet.title = "样本02月"
    target_sheet.append(["说明"])
    target_sheet.append(["余额表"])
    target_sheet.append(["科目编码", "科目名称", "核算账簿", "期初余额", None, "本期发生", None, "本年累计", None, "期末余额", None])
    target_sheet.append([None, None, None, "方向", "本币金额", "借方本币", "贷方本币", "借方本币", "贷方本币", "方向", "本币金额"])
    target_sheet.append(["22110102", "应付职工薪酬_工资_员工工资", "样本项目", "贷", 30000, 30000, 30000, 30000, 30000, "平", None])
    target_sheet.append(["6601010102", "销售费用_职工薪酬_工资_员工工资", "样本项目", "平", None, 30000, None, 60000, None, "借", 30000])
    target_sheet.append(["66010105", "销售费用_职工薪酬_职工福利", "样本项目", "平", None, 2000, None, 4000, None, "借", 2000])
    target_sheet.append(["6601010599", "销售费用_职工薪酬_职工福利_其他福利费", "样本项目", "平", None, 2000, None, 4000, None, "借", 2000])
    target_sheet.append(["660143", "销售费用_企划费用", "样本项目", "平", None, 1500, None, 3000, None, "借", 1500])
    target_sheet.append(["66014301", "销售费用_企划费用_美陈费用", "样本项目", "平", None, 1500, None, 3000, None, "借", 1500])

    prior_sheet = workbook.create_sheet("样本01月")
    prior_sheet.append(["说明"])
    prior_sheet.append(["余额表"])
    prior_sheet.append(["科目编码", "科目名称", "核算账簿", "期初余额", None, "本期发生", None, "本年累计", None, "期末余额", None])
    prior_sheet.append([None, None, None, "方向", "本币金额", "借方本币", "贷方本币", "借方本币", "贷方本币", "方向", "本币金额"])
    prior_sheet.append(["660111", "销售费用_招待费", "样本项目", "平", None, 500, None, 500, None, "借", 500])
    prior_sheet.append(["66020107", "管理费用_职工薪酬_职工教育经费", "样本项目", "平", None, 800, None, 800, None, "借", 800])

    contract_sheet = workbook.create_sheet("样本合同台账")
    contract_sheet.append([None, None, "1月", "2月"])
    contract_sheet.append([None, "承揽合同", 0, 9999])
    contract_sheet.append(["序号", "标题", "归属成本公司", "归属成本部门", "申请人", "合同类型", "合同性质", "合同状态", "合同原件", "合同编号", "合同单据编号", "供应商名称", "单据状态", "业务类型", "费用项", "审批完成日期", "合同开始日期", "合同结束日期", "合同总金额", "合同是否计提", "合同是否摊销", "已计提金额", "已摊销金额", "税额", "已付金额", "到票金额", "未付金额"])
    contract_sheet.append([
        1,
        "样本公司企划推广合同",
        "样本项目",
        "企划部",
        "测试人",
        "承揽合同",
        "标准合同",
        "执行中",
        "无",
        "HT-001",
        "DJ-001",
        "样本广告供应商",
        "审批通过",
        "企划推广费",
        "美陈费",
        "2026-02-10",
        "2026-02-12",
        "2026-02-14",
        9999,
        "否",
        "否",
        None,
        None,
        None,
        None,
        None,
        9999,
    ])

    workbook.save(file_path)
    workbook.close()
    return file_path


def test_validate_file_path_rejects_non_excel_with_explicit_extensions(tmp_path):
    """显式声明 Excel 扩展名时，非 Excel 文件应被拒绝"""
    data_file = tmp_path / "financial_data.txt"
    data_file.write_text("demo", encoding="utf-8")

    with pytest.raises(ValueError, match="财务数据文件格式不支持"):
        validate_file_path(str(data_file), "财务数据", [".xlsx", ".xls"])


def test_validate_file_path_accepts_excel_with_explicit_extensions(tmp_path):
    """显式声明 Excel 扩展名时，Excel 文件应通过校验"""
    data_file = tmp_path / "financial_data.xlsx"
    data_file.write_text("demo", encoding="utf-8")

    result = validate_file_path(str(data_file), "财务数据", [".xlsx", ".xls"])

    assert result == data_file


def test_calculate_taxes_preserves_validation_error_type():
    """税金校验失败时应抛出原始 ValidationError，而不是 secondary NameError"""
    config_manager = _build_config_manager()

    with pytest.raises(ValidationError, match="销售额不能为负数"):
        calculate_taxes(
            {
                "sales": {"amount": -1},
                "purchases": {"amount": 0},
                "vat_rate": 0.13,
            },
            config_manager,
        )


def test_calculate_adjustments_accepts_config_manager_instance():
    """纳税调整流程应能直接复用已有 ConfigManager 实例"""
    config_manager = _build_config_manager()

    result = calculate_adjustments({}, config_manager)

    assert result == {}


def test_ensure_default_template_creates_missing_file(tmp_path):
    """默认模板不存在时应能自动生成"""
    template_path = tmp_path / "generated_template.xlsx"

    resolved_path = ensure_default_template(template_path)

    assert resolved_path == template_path
    assert template_path.exists()


def test_run_tax_workflow_generates_outputs_and_summary(tmp_path):
    """完整工作流应生成底稿和调整报告"""
    data_file = _build_input_workbook(tmp_path / "financial_data.xlsx")
    template_path = ensure_default_template(tmp_path / "template.xlsx")
    output_dir = tmp_path / "outputs"

    result = run_tax_workflow(
        data_file=str(data_file),
        template_file=str(template_path),
        output_dir=str(output_dir),
        company_type="一般企业",
        region="市区",
    )

    assert Path(result["output_excel"]).exists()
    assert Path(result["output_report"]).exists()
    assert len(result["output_files"]) == 2
    assert result["summary"]["vat"] > 0
    assert result["summary"]["income_tax"] > 0
    assert result["summary"]["total"] >= result["summary"]["vat"]

    report_content = Path(result["output_report"]).read_text(encoding="utf-8")
    assert "纳税调整明细报告" in report_content
    assert "业务招待费" in report_content


def test_run_tax_workflow_writes_trace_files(tmp_path):
    """完整工作流应可输出运行追踪文件"""
    data_file = _build_input_workbook(tmp_path / "trace_financial_data.xlsx")
    template_path = ensure_default_template(tmp_path / "trace_template.xlsx")
    output_dir = tmp_path / "trace_outputs"
    trace_dir = tmp_path / "trace_logs"

    result = run_tax_workflow(
        data_file=str(data_file),
        template_file=str(template_path),
        output_dir=str(output_dir),
        trace_output_dir=str(trace_dir),
        company_type="一般企业",
        region="市区",
    )

    json_trace = Path(result["trace_files"]["json"])
    markdown_trace = Path(result["trace_files"]["markdown"])
    assert json_trace.exists()
    assert markdown_trace.exists()

    trace_payload = json.loads(json_trace.read_text(encoding="utf-8"))
    assert trace_payload["events"]
    assert trace_payload["worksheet_changes"]
    assert any(event["stage"] == "load_financial_data" for event in trace_payload["events"])


def test_run_tax_workflow_supports_legacy_tax_workbook(tmp_path):
    """历史税金底稿格式也应能提取关键数据并完成工作流"""
    data_file = _build_legacy_input_workbook(tmp_path / "legacy_2月.xlsx")
    template_path = ensure_default_template(tmp_path / "legacy_template.xlsx")
    output_dir = tmp_path / "legacy_outputs"

    financial_data = load_financial_data(str(data_file))
    result = run_tax_workflow(
        data_file=str(data_file),
        template_file=str(template_path),
        output_dir=str(output_dir),
        company_type="一般企业",
        region="市区",
    )

    assert financial_data["output_tax"] == 8000
    assert financial_data["input_tax"] == 1000
    assert financial_data["vat_payable"] == 7000
    assert financial_data["sales"]["amount"] == 113000
    assert financial_data["revenue"] == 100000
    assert financial_data["income"]["total"] == 105000
    assert financial_data["expenses"]["total"] == 47000
    assert financial_data["total_wages"] == 30000
    assert financial_data["welfare_expense"]["amount"] == 2000
    assert financial_data["union_expense"]["amount"] == 600

    assert result["summary"]["vat"] == 7000
    assert result["summary"]["income_tax"] == 14500
    assert Path(result["output_excel"]).exists()
    assert Path(result["output_report"]).exists()


def test_load_financial_data_legacy_deduplicates_parent_accounts_and_uses_cumulative_fallback(tmp_path):
    """历史账簿应避免父子科目重复累计，并在当月缺失时回退累计金额"""
    data_file = _build_legacy_adjustment_workbook(tmp_path / "legacy_adjustment_2月.xlsx")

    financial_data = load_financial_data(str(data_file))

    assert financial_data["total_wages"] == 30000
    assert financial_data["welfare_expense"]["amount"] == 2000
    assert financial_data["advertising_expense"]["amount"] == 1500
    assert financial_data["entertainment_expense"]["amount"] == 500
    assert financial_data["education_expense"]["amount"] == 800
    assert financial_data["advertising_review"]["contract_candidate_count"] == 1
    assert financial_data["advertising_review"]["contract_candidate_total"] == 9999
    assert financial_data["advertising_review"]["booked_expense_amount"] == 1500
