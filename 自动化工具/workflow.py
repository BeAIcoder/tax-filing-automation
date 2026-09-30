import json
import logging
import os
import tempfile
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable, Dict, Optional

from core.config_manager import ConfigManager
from core.excel_cleaner import ExcelCleaner
from core.exceptions import TaxCalculationError, ValidationError
from core.fill_worksheet import FillWorksheet
from core.tax_adjustment import TaxAdjustment
from core.tax_calculator import TaxCalculator
from tax_core.models import FinancialData
from templates.create_template import create_tax_worksheet_template
from constants import ADJUSTMENT_KEY_MAPPING, REGION_LOCATION_MAPPING
from serializers import (
    _apply_tax_config_overrides,
    _append_issue,
    _append_trace_event,
    _build_trace_diff,
    _build_worksheet_adjustment_payload,
    _build_worksheet_tax_payload,
    _extract_adjustment_amount,
    _sanitize_trace_value,
    _write_workflow_trace_files,
    summarize_tax_results,
)

logger = logging.getLogger(__name__)

DEFAULT_TEMPLATE_PATH = Path(__file__).parent / "templates" / "底稿模板.xlsx"


def validate_file_path(file_path, file_type="excel", expected_extensions=None):
    if not file_path:
        raise ValueError(f"{file_type}文件路径不能为空")
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"{file_type}文件不存在: {file_path}")
    valid_extensions = expected_extensions
    if valid_extensions is None and file_type == "excel":
        valid_extensions = [".xlsx", ".xls"]
    if valid_extensions is not None and path.suffix.lower() not in valid_extensions:
        valid_suffix_text = "/".join(valid_extensions)
        raise ValueError(f"{file_type}文件格式不支持: {path.suffix}，请使用 {valid_suffix_text}")
    return path


def ensure_default_template(template_path=None):
    target_path = Path(template_path) if template_path else DEFAULT_TEMPLATE_PATH
    if not target_path.exists():
        logger.info("默认模板不存在，正在自动生成: %s", target_path)
        create_tax_worksheet_template(output_path=target_path)
    return target_path


def load_financial_data(excel_path):
    cleaner = ExcelCleaner()
    data = cleaner.read_excel(excel_path)
    return cleaner.clean_data(data)


def _create_runtime_config_manager(tax_config_overrides=None):
    base_config_path = Path(__file__).parent / "config" / "tax_config.json"
    temp_config_path = None
    if not tax_config_overrides:
        return ConfigManager(str(base_config_path)), None
    with open(base_config_path, "r", encoding="utf-8") as config_file:
        config_data = json.load(config_file)
    _apply_tax_config_overrides(config_data, tax_config_overrides)
    temp_file = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8")
    try:
        json.dump(config_data, temp_file, ensure_ascii=False, indent=2)
    finally:
        temp_file.close()
    temp_config_path = Path(temp_file.name)
    return ConfigManager(str(temp_config_path)), temp_config_path


def _apply_runtime_context(financial_data, company_type=None, region=None):
    fd = FinancialData.from_dict(financial_data) if not isinstance(financial_data, FinancialData) else financial_data
    if company_type:
        fd.company_type = company_type
        fd.is_small_micro = company_type == "小微企业"
    if region:
        fd.region = region
        fd.location_type = REGION_LOCATION_MAPPING.get(region, "city")
    return fd


def _ensure_dict(financial_data):
    if isinstance(financial_data, FinancialData):
        return financial_data.to_dict()
    return financial_data


def calculate_taxes(financial_data, config_manager):
    fd = _ensure_dict(financial_data)
    tax_calc = TaxCalculator(config_manager=config_manager)
    results = {}
    try:
        if "output_tax" in fd or "input_tax" in fd:
            output_tax = fd.get("output_tax", 0)
            input_tax = fd.get("input_tax", 0)
            vat_payable_result = tax_calc.calculate_vat_payable(output_tax=output_tax, input_tax=input_tax)
            direct_vat_payable = fd.get("vat_payable")
            carryforward_input_tax = fd.get("carryforward_input_tax", 0)
            results["增值税"] = {
                "销项税额": vat_payable_result["output_tax"],
                "进项税额": vat_payable_result["input_tax"],
                "应纳增值税额": (
                    Decimal(str(direct_vat_payable))
                    if direct_vat_payable is not None
                    else vat_payable_result["vat_payable"]
                ),
                "留抵税额": Decimal(str(carryforward_input_tax))
                if carryforward_input_tax
                else vat_payable_result["excess_input_tax"],
                "适用税率": Decimal(str(fd.get("vat_rate", 0))),
                "rate_type": fd.get("rate_type", "mixed"),
            }
        elif "sales" in fd or "purchases" in fd:
            sales_amount = fd.get("sales", {}).get("amount", 0)
            purchases_amount = fd.get("purchases", {}).get("amount", 0)
            vat_rate = fd.get("vat_rate")
            rate_type = fd.get("rate_type", "general")
            is_tax_included = fd.get("is_tax_included", True)
            results["增值税"] = tax_calc.calculate_vat(
                sales_amount=sales_amount, purchases_amount=purchases_amount,
                vat_rate=vat_rate, rate_type=rate_type, is_tax_included=is_tax_included,
            )
        if "增值税" in results:
            vat_payable = results["增值税"].get("应纳增值税额", 0)
            location_type = fd.get("location_type", "city")
            results["附加税"] = tax_calc.calculate_surcharges(vat_payable=vat_payable, location_type=location_type)
        if "income" in fd or "expenses" in fd:
            total_income = fd.get("income", {}).get("total", 0)
            total_expenses = fd.get("expenses", {}).get("total", 0)
            is_small_micro = fd.get("is_small_micro", False)
            is_high_tech = fd.get("is_high_tech", False)
            results["企业所得税"] = tax_calc.calculate_income_tax(
                total_income=total_income, total_deductions=total_expenses,
                is_small_micro=is_small_micro, is_high_tech=is_high_tech,
            )
    except TaxCalculationError as exc:
        logger.error("税金计算失败: %s", exc)
        raise
    return results


def calculate_adjustments(financial_data, config_manager):
    fd = _ensure_dict(financial_data)
    adj_calc = TaxAdjustment(config_manager=config_manager)
    adjustments = {}
    try:
        if "entertainment_expense" in fd:
            adjustments["业务招待费"] = adj_calc.calculate_entertainment_expense_adjustment(
                actual_expense=fd["entertainment_expense"].get("amount", 0),
                sales_revenue=fd.get("revenue", 0),
            )
        if "advertising_expense" in fd:
            adjustments["广告费"] = adj_calc.calculate_advertising_expense_adjustment(
                actual_expense=fd["advertising_expense"].get("amount", 0),
                sales_revenue=fd.get("revenue", 0),
                previous_carry_forward=fd["advertising_expense"].get("carryover", 0),
            )
        if "welfare_expense" in fd:
            adjustments["职工福利费"] = adj_calc.calculate_welfare_expense_adjustment(
                actual_expense=fd["welfare_expense"].get("amount", 0),
                total_wages=fd.get("total_wages", 0),
            )
        if "union_expense" in fd:
            adjustments["工会经费"] = adj_calc.calculate_union_expense_adjustment(
                actual_expense=fd["union_expense"].get("amount", 0),
                total_wages=fd.get("total_wages", 0),
            )
        if "education_expense" in fd:
            adjustments["职工教育经费"] = adj_calc.calculate_education_expense_adjustment(
                actual_expense=fd["education_expense"].get("amount", 0),
                total_wages=fd.get("total_wages", 0),
                previous_carry_forward=fd["education_expense"].get("carryover", 0),
            )
        if "donation_expense" in fd:
            adjustments["捐赠支出"] = adj_calc.calculate_donation_expense_adjustment(
                actual_expense=fd["donation_expense"].get("amount", 0),
                total_profit=fd.get("accounting_profit", 0),
                previous_carry_forward=fd["donation_expense"].get("carryover", 0),
            )
        if "rd_expense" in fd:
            adjustments["研发费用加计扣除"] = adj_calc.calculate_rd_deduction(
                actual_rd_expense=fd["rd_expense"].get("amount", 0)
            )
    except TaxCalculationError as exc:
        logger.error("纳税调整计算失败: %s", exc)
        raise
    return adjustments


def fill_tax_worksheet(template_path, output_path, tax_results, adjustment_results, financial_data):
    filler = FillWorksheet(template_path)
    filler.load_template()
    filler.fill_tax_calculation("税金计算", _build_worksheet_tax_payload(tax_results))
    filler.fill_tax_adjustment("纳税调整", _build_worksheet_adjustment_payload(adjustment_results))
    filler.fill_financial_data("基础数据", financial_data)
    filler.save(output_path, overwrite=True)
    return filler.get_change_log()


def generate_adjustment_report(adjustment_results, output_path):
    report_lines = [
        "=" * 60, "纳税调整明细报告",
        f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "=" * 60, "",
    ]
    total_adjustment = 0.0
    for adj_type, result in adjustment_results.items():
        report_lines.append(f"\n【{adj_type}调整】")
        report_lines.append("-" * 40)
        for key, value in result.items():
            if isinstance(value, (int, float, Decimal)):
                report_lines.append(f"  {key}: {float(value):,.2f} 元")
            else:
                report_lines.append(f"  {key}: {value}")
        adjustment_amount = _extract_adjustment_amount(result)
        total_adjustment += adjustment_amount
        report_lines.append(f"  本项调整额: {adjustment_amount:,.2f} 元")
    report_lines.append("\n" + "=" * 60)
    report_lines.append(f"纳税调整总额: {total_adjustment:,.2f} 元")
    report_lines.append("=" * 60)
    with open(output_path, "w", encoding="utf-8") as report_file:
        report_file.write("\n".join(report_lines))
    return total_adjustment


def _notify_progress(progress_callback, message, percent):
    if progress_callback:
        progress_callback(message, percent)


def run_tax_workflow(
    data_file, template_file=None, output_dir=None, company_type=None,
    region=None, tax_config_overrides=None, progress_callback=None,
    workflow_logger=None, trace_output_dir=None,
):
    workflow_logger = workflow_logger or logger
    temp_config_path = None
    current_stage = "startup"
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    trace_data = {
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "input_file": str(data_file),
        "template_file": str(template_file or ""),
        "company_type": company_type or "",
        "region": region or "",
        "events": [],
        "issues": [],
        "worksheet_changes": [],
    }
    trace_dir = Path(trace_output_dir) if trace_output_dir else None
    output_excel = None
    output_report = None
    try:
        current_stage = "config_init"
        _notify_progress(progress_callback, "初始化配置...", 5)
        config_manager, temp_config_path = _create_runtime_config_manager(tax_config_overrides=tax_config_overrides)
        workflow_logger.info("配置管理器初始化完成")
        _append_trace_event(trace_data, current_stage, {
            "tax_config_override_count": len(tax_config_overrides or {}),
            "temp_config_path": str(temp_config_path) if temp_config_path else "",
        }, "配置管理器初始化完成")

        current_stage = "validate_inputs"
        _notify_progress(progress_callback, "校验输入文件...", 10)
        validate_file_path(data_file, "财务数据", [".xlsx", ".xls"])
        resolved_template = ensure_default_template(template_file)
        validate_file_path(str(resolved_template), "底稿模板", [".xlsx", ".xls"])
        _append_trace_event(trace_data, current_stage, {"resolved_template": str(resolved_template)}, "输入文件校验完成")

        current_stage = "load_financial_data"
        _notify_progress(progress_callback, "加载财务数据...", 25)
        loaded_financial_data = load_financial_data(data_file)
        _append_trace_event(trace_data, current_stage, loaded_financial_data, "财务数据加载完成")
        fd = _apply_runtime_context(loaded_financial_data, company_type=company_type, region=region)
        financial_data = fd.to_dict()
        _append_trace_event(trace_data, "runtime_context_applied", {
            "changes": _build_trace_diff(loaded_financial_data, financial_data),
        }, "运行上下文已应用")
        workflow_logger.info("财务数据加载完成，共 %s 个数据项", len(financial_data))
        advertising_review = financial_data.get("advertising_review", {}) or {}
        if advertising_review.get("needs_manual_review"):
            _append_issue(trace_data, "warning", "广告合同需人工复核", advertising_review.get("summary_text", ""), stage="load_financial_data")

        current_stage = "calculate_taxes"
        _notify_progress(progress_callback, "计算税金...", 45)
        tax_results = calculate_taxes(financial_data, config_manager)
        workflow_logger.info("税金计算完成，共 %s 个税种", len(tax_results))
        _append_trace_event(trace_data, current_stage, tax_results, "税金计算完成")

        current_stage = "calculate_adjustments"
        _notify_progress(progress_callback, "计算纳税调整...", 65)
        adjustment_results = calculate_adjustments(financial_data, config_manager)
        total_adjustment = sum(_extract_adjustment_amount(result) for result in adjustment_results.values())
        workflow_logger.info("纳税调整计算完成，共 %s 个调整项目", len(adjustment_results))
        workflow_logger.info("纳税调整总额: %s 元", f"{total_adjustment:,.2f}")
        _append_trace_event(trace_data, current_stage, {"adjustment_results": adjustment_results, "total_adjustment": total_adjustment}, "纳税调整计算完成")

        current_stage = "generate_outputs"
        _notify_progress(progress_callback, "生成输出文件...", 80)
        if output_dir is None:
            output_dir = Path(__file__).parent.parent / "生成的底稿"
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        output_excel = output_dir / f"税务底稿_{timestamp}.xlsx"
        output_report = output_dir / f"调整报告_{timestamp}.txt"
        worksheet_changes = fill_tax_worksheet(
            template_path=str(resolved_template), output_path=str(output_excel),
            tax_results=tax_results, adjustment_results=adjustment_results, financial_data=financial_data,
        )
        generate_adjustment_report(adjustment_results, str(output_report))
        trace_data["worksheet_changes"] = _sanitize_trace_value(worksheet_changes)
        _append_trace_event(trace_data, current_stage, {
            "worksheet_change_count": len(worksheet_changes),
            "output_excel": str(output_excel), "output_report": str(output_report),
        }, "输出文件生成完成")
        if not worksheet_changes:
            _append_issue(trace_data, "warning", "未检测到单元格写入变化",
                          "底稿填充过程没有记录到任何单元格变化，请人工确认模板与填报输出。", stage=current_stage)

        output_files = [
            {"name": output_excel.name, "type": "Excel", "size": f"{output_excel.stat().st_size / 1024:.1f} KB", "path": str(output_excel)},
            {"name": output_report.name, "type": "文本", "size": f"{output_report.stat().st_size / 1024:.1f} KB", "path": str(output_report)},
        ]
        trace_files = {}
        if trace_dir is not None:
            trace_data["finished_at"] = datetime.now().isoformat(timespec="seconds")
            trace_data["summary"] = summarize_tax_results(tax_results)
            trace_files = _write_workflow_trace_files(trace_data, trace_dir, timestamp)
            _append_trace_event(trace_data, "trace_written", trace_files, "运行追踪文件已写出")

        _notify_progress(progress_callback, "处理完成", 100)
        return {
            "financial_data": financial_data,
            "tax_results": tax_results,
            "adjustment_results": adjustment_results,
            "summary": summarize_tax_results(tax_results),
            "output_excel": str(output_excel),
            "output_report": str(output_report),
            "output_files": output_files,
            "trace_files": trace_files,
        }
    except Exception as exc:
        _append_issue(trace_data, "error", type(exc).__name__, str(exc), stage=current_stage)
        if trace_dir is not None:
            trace_data["finished_at"] = datetime.now().isoformat(timespec="seconds")
            trace_data["summary"] = {}
            _write_workflow_trace_files(trace_data, trace_dir, timestamp)
        raise
    finally:
        if temp_config_path:
            temp_config_path.unlink(missing_ok=True)
