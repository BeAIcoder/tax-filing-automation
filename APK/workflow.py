import logging
import os
import sys
from pathlib import Path

_apk_dir = os.path.dirname(os.path.abspath(__file__))
_repo_root = os.path.dirname(_apk_dir)
sys.path.insert(0, _apk_dir)
if _repo_root not in sys.path:
    sys.path.insert(0, _repo_root)

try:
    from kivy.utils import platform as kivy_platform
except ImportError:
    kivy_platform = None

from tax_core.config.manager import ConfigManager
from tax_core.calculators.tax_calculator import TaxCalculator
from tax_core.calculators.tax_adjustment import TaxAdjustment
from tax_core.io.excel_cleaner import ExcelCleaner
from tax_core.io.fill_worksheet import FillWorksheet
from tax_core.exceptions import TaxCalculationError, ValidationError
from tax_core.models import FinancialData

ADJUSTMENT_KEY_MAPPING = {
    "业务招待费": "entertainment_expense",
    "广告费": "advertising_expense",
    "职工福利费": "welfare_expense",
    "工会经费": "union_expense",
    "职工教育经费": "education_expense",
    "捐赠支出": "donation_expense",
    "研发费用加计扣除": "rd_deduction",
}

REGION_LOCATION_MAPPING = {
    "市区": "city",
    "县镇": "county",
    "其他": "town",
}

logger = logging.getLogger(__name__)

DEFAULT_TEMPLATE_PATH = Path(__file__).parent / "templates" / "底稿模板.xlsx"


def get_android_output_dir():
    if kivy_platform == "android":
        app_dir = os.path.dirname(os.path.abspath(__file__))
        output_dir = os.path.join(os.path.dirname(app_dir), "output")
        os.makedirs(output_dir, exist_ok=True)
        return output_dir
    return None


def ensure_default_template(template_path=None):
    from templates.create_template import create_tax_worksheet_template
    target_path = Path(template_path) if template_path else DEFAULT_TEMPLATE_PATH
    if not target_path.exists():
        logger.info("默认模板不存在，正在自动生成: %s", target_path)
        target_path.parent.mkdir(parents=True, exist_ok=True)
        create_tax_worksheet_template(output_path=target_path)
    return target_path


def load_financial_data(excel_path):
    cleaner = ExcelCleaner()
    data = cleaner.read_excel(excel_path)
    return cleaner.clean_data(data)


def _extract_adjustment_amount(result):
    return float(result.get("adjustment", result.get("调整金额", 0)) or 0)


def summarize_tax_results(tax_results):
    vat_amount = float(tax_results.get("增值税", {}).get("应纳增值税额", 0) or 0)
    surcharge_amount = float(tax_results.get("附加税", {}).get("附加税合计", 0) or 0)
    income_tax_amount = float(tax_results.get("企业所得税", {}).get("应纳税额", 0) or 0)
    stamp_duty_amount = float(tax_results.get("印花税", {}).get("stamp_duty", 0) or 0)
    dpf_amount = float(tax_results.get("残保金", {}).get("guarantee_fund", 0) or 0)
    return {
        "vat": vat_amount,
        "surcharge": surcharge_amount,
        "income_tax": income_tax_amount,
        "stamp_duty": stamp_duty_amount,
        "dpf": dpf_amount,
        "total": vat_amount + surcharge_amount + income_tax_amount + stamp_duty_amount + dpf_amount,
    }


def _build_worksheet_tax_payload(tax_results):
    vat_result = tax_results.get("增值税", {})
    surcharge_result = tax_results.get("附加税", {})
    income_tax_result = tax_results.get("企业所得税", {})
    summary = summarize_tax_results(tax_results)
    return {
        "vat": {
            "output_tax": vat_result.get("销项税额", 0),
            "input_tax": vat_result.get("进项税额", 0),
            "vat_payable": vat_result.get("应纳增值税额", 0),
        },
        "surcharges": {
            "urban_construction_tax": surcharge_result.get("城市维护建设税", 0),
            "urban_construction_rate": surcharge_result.get("城建税率", 0),
            "education_surcharge": surcharge_result.get("教育费附加", 0),
            "local_education_surcharge": surcharge_result.get("地方教育附加", 0),
            "total_surcharge": surcharge_result.get("附加税合计", 0),
        },
        "income_tax": {
            "taxable_income": income_tax_result.get("应纳税所得额", 0),
            "tax_amount": income_tax_result.get("应纳税额", 0),
            "effective_rate": income_tax_result.get("实际税负", income_tax_result.get("适用税率", 0)),
        },
        "total_tax": summary["total"],
    }


def _build_worksheet_adjustment_payload(adjustment_results):
    payload = {}
    for display_name, result in adjustment_results.items():
        item_key = ADJUSTMENT_KEY_MAPPING.get(display_name)
        if item_key:
            payload[item_key] = result
    total_adjustment = sum(_extract_adjustment_amount(r) for r in adjustment_results.values())
    payload["summary"] = {"total_adjustment": total_adjustment, "adjustment_type": "调增" if total_adjustment < 0 else "调减"}
    return payload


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
        if "output_tax" in financial_data or "input_tax" in financial_data:
            output_tax = financial_data.get("output_tax", 0)
            input_tax = financial_data.get("input_tax", 0)
            vat_payable_result = tax_calc.calculate_vat_payable(output_tax=output_tax, input_tax=input_tax)
            direct_vat_payable = financial_data.get("vat_payable")
            carryforward_input_tax = financial_data.get("carryforward_input_tax", 0)
            from decimal import Decimal as _Decimal
            results["增值税"] = {
                "销项税额": vat_payable_result["output_tax"],
                "进项税额": vat_payable_result["input_tax"],
                "应纳增值税额": _Decimal(str(direct_vat_payable)) if direct_vat_payable is not None else vat_payable_result["vat_payable"],
                "留抵税额": _Decimal(str(carryforward_input_tax)) if carryforward_input_tax else vat_payable_result["excess_input_tax"],
                "适用税率": _Decimal(str(financial_data.get("vat_rate", 0))),
                "rate_type": financial_data.get("rate_type", "mixed"),
            }
        elif "sales" in financial_data or "purchases" in financial_data:
            sales_amount = financial_data.get("sales", {}).get("amount", 0)
            purchases_amount = financial_data.get("purchases", {}).get("amount", 0)
            vat_rate = financial_data.get("vat_rate")
            rate_type = financial_data.get("rate_type", "general")
            is_tax_included = financial_data.get("is_tax_included", True)
            results["增值税"] = tax_calc.calculate_vat(
                sales_amount=sales_amount, purchases_amount=purchases_amount,
                vat_rate=vat_rate, rate_type=rate_type, is_tax_included=is_tax_included,
            )
        if "增值税" in results:
            vat_payable = results["增值税"].get("应纳增值税额", 0)
            location_type = financial_data.get("location_type", "city")
            results["附加税"] = tax_calc.calculate_surcharges(vat_payable=vat_payable, location_type=location_type)
        if "income" in financial_data or "expenses" in financial_data:
            total_income = financial_data.get("income", {}).get("total", 0)
            total_expenses = financial_data.get("expenses", {}).get("total", 0)
            is_small_micro = financial_data.get("is_small_micro", False)
            is_high_tech = financial_data.get("is_high_tech", False)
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
                actual_rd_expense=fd["rd_expense"].get("amount", 0),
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
    from decimal import Decimal as _Decimal
    from datetime import datetime as _dt
    report_lines = [
        "=" * 60, "纳税调整明细报告",
        f"生成时间: {_dt.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "=" * 60, "",
    ]
    total_adjustment = 0.0
    for adj_type, result in adjustment_results.items():
        report_lines.append(f"\n【{adj_type}调整】")
        report_lines.append("-" * 40)
        for key, value in result.items():
            if isinstance(value, (int, float, _Decimal)):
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
    workflow_logger=None,
):
    import json
    import tempfile

    workflow_logger = workflow_logger or logger
    temp_config_path = None
    timestamp_str = __import__("datetime").datetime.now().strftime("%Y%m%d_%H%M%S")

    try:
        _notify_progress(progress_callback, "初始化配置...", 5)
        config_path = Path(__file__).parent / "config" / "tax_config.json"
        if tax_config_overrides:
            with open(config_path, "r", encoding="utf-8") as cf:
                config_data = json.load(cf)
            for label, raw_value in tax_config_overrides.items():
                from tax_core.helpers import safe_float
                text = str(raw_value).strip()
                if text == "免征":
                    parsed = 0.0
                elif text.endswith("‰"):
                    parsed = float(text[:-1]) / 1000
                elif text.endswith("%"):
                    parsed = float(text[:-1]) / 100
                else:
                    try:
                        parsed = float(text)
                    except ValueError:
                        continue
                TAX_OVERRIDE_PATHS_LOCAL = {
                    "增值税（一般纳税人）": ("tax_rates", "vat", "rates", "general"),
                    "增值税（小规模纳税人）": ("tax_rates", "vat", "rates", "simplified"),
                    "企业所得税（一般企业）": ("tax_rates", "income_tax", "rates", "standard"),
                    "城市维护建设税（市区）": ("tax_rates", "surcharges", "rates", "urban_construction", "city"),
                    "教育费附加": ("tax_rates", "surcharges", "rates", "education_surcharge"),
                }
                path = TAX_OVERRIDE_PATHS_LOCAL.get(label)
                if not path:
                    continue
                current = config_data
                for key in path[:-1]:
                    current = current[key]
                current[path[-1]] = parsed
            temp_file = tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False, encoding="utf-8")
            try:
                json.dump(config_data, temp_file, ensure_ascii=False, indent=2)
            finally:
                temp_file.close()
            config_manager = ConfigManager(temp_file.name)
            temp_config_path = Path(temp_file.name)
        else:
            config_manager = ConfigManager(str(config_path))

        workflow_logger.info("配置管理器初始化完成")

        _notify_progress(progress_callback, "校验输入文件...", 10)
        resolved_template = ensure_default_template(template_file)

        _notify_progress(progress_callback, "加载财务数据...", 25)
        loaded_financial_data = load_financial_data(data_file)
        fd = _apply_runtime_context(loaded_financial_data, company_type=company_type, region=region)
        financial_data = fd.to_dict()
        workflow_logger.info("财务数据加载完成，共 %s 个数据项", len(financial_data))

        _notify_progress(progress_callback, "计算税金...", 45)
        tax_results = calculate_taxes(financial_data, config_manager)
        workflow_logger.info("税金计算完成，共 %s 个税种", len(tax_results))

        _notify_progress(progress_callback, "计算纳税调整...", 65)
        adjustment_results = calculate_adjustments(financial_data, config_manager)
        total_adjustment = sum(_extract_adjustment_amount(r) for r in adjustment_results.values())
        workflow_logger.info("纳税调整计算完成，总额: %s 元", f"{total_adjustment:,.2f}")

        _notify_progress(progress_callback, "生成输出文件...", 80)
        if output_dir is None:
            android_dir = get_android_output_dir()
            if android_dir:
                output_dir = Path(android_dir)
            else:
                output_dir = Path(__file__).parent / "output"
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        output_excel = output_dir / f"税务底稿_{timestamp_str}.xlsx"
        output_report = output_dir / f"调整报告_{timestamp_str}.txt"

        fill_tax_worksheet(
            template_path=str(resolved_template), output_path=str(output_excel),
            tax_results=tax_results, adjustment_results=adjustment_results,
            financial_data=financial_data,
        )
        generate_adjustment_report(adjustment_results, str(output_report))
        workflow_logger.info("输出文件生成完成")

        output_files = [
            {"name": output_excel.name, "type": "Excel", "size": f"{output_excel.stat().st_size / 1024:.1f} KB", "path": str(output_excel)},
            {"name": output_report.name, "type": "文本", "size": f"{output_report.stat().st_size / 1024:.1f} KB", "path": str(output_report)},
        ]

        _notify_progress(progress_callback, "处理完成", 100)
        return {
            "financial_data": financial_data,
            "tax_results": tax_results,
            "adjustment_results": adjustment_results,
            "summary": summarize_tax_results(tax_results),
            "output_excel": str(output_excel),
            "output_report": str(output_report),
            "output_files": output_files,
        }
    except Exception as exc:
        workflow_logger.error("处理失败: %s", exc)
        raise
    finally:
        if temp_config_path:
            temp_config_path.unlink(missing_ok=True)
