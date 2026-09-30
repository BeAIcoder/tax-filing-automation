# -*- coding: utf-8 -*-
"""
Excel清理工具模块
提供Excel数据读取、清洗、格式化功能
"""

import os
import re
from decimal import Decimal
from typing import Dict, Any, List, Optional, Union
from pathlib import Path
import logging

try:
    from openpyxl import load_workbook, Workbook
    from openpyxl.utils import get_column_letter
    from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
except ImportError:
    raise ImportError("请安装 openpyxl: pip install openpyxl")

from tax_core.helpers import safe_float, is_numeric, validate_path


logger = logging.getLogger(__name__)


class ExcelCleaner:
    """
    Excel清理工具类
    负责读取、清洗、验证财务数据
    """
    
    def __init__(self, file_path: str = None):
        """
        初始化Excel清理工具
        
        Args:
            file_path: Excel文件路径
        """
        self.file_path = file_path
        self.workbook = None
        self.sheet = None

    LABEL_ALIASES = {
        "revenue": ["营业收入", "主营业务收入", "收入总额"],
        "total_income": ["收入总额", "营业收入", "主营业务收入"],
        "total_expenses": ["营业成本", "成本费用总额", "扣除总额", "支出总额"],
        "total_wages": ["工资总额", "工资薪金", "工资薪金总额"],
        "accounting_profit": ["利润总额", "会计利润"],
        "sales_amount": ["增值税销项", "销售额", "应税销售额"],
        "purchases_amount": ["增值税进项", "采购额", "应税采购额"],
        "output_tax": ["销项税额"],
        "input_tax": ["进项税额"],
        "input_tax_transfer": ["进项税额转出"],
        "carryforward_input_tax": ["上期留抵税额", "上期留抵税额（=期初）"],
        "vat_payable": ["应交增值税", "应纳增值税额"],
        "other_business_income": ["其他业务收入"],
        "other_gains": ["其他收益"],
        "main_cost": ["主营业务成本"],
        "sales_expense": ["销售费用"],
        "management_expense": ["管理费用"],
        "finance_expense": ["财务费用"],
        "surcharge_expense": ["税金及附加"],
        "entertainment_expense": ["业务招待费"],
        "advertising_expense": ["广告费", "广告费和业务宣传费"],
        "welfare_expense": ["职工福利费", "福利费"],
        "union_expense": ["工会经费"],
        "education_expense": ["职工教育经费"],
        "donation_expense": ["捐赠支出", "公益性捐赠"],
        "rd_expense": ["研发费用"],
    }

    LEGACY_MONTH_SHEET_KEYWORDS = ("月",)

    LEGACY_ADVERTISING_KEYWORDS = (
        "广告费",
        "宣传费",
        "企划费用",
        "企划推广费",
        "推广费",
        "美陈费用",
        "美陈费",
        "媒体宣传费",
        "业务宣传费",
    )

    LEGACY_CONTRACT_ADVERTISING_KEYWORDS = (
        "企划推广费",
        "媒体宣传费",
        "美陈费",
        "PR活动费",
        "广告",
        "宣传",
        "推广",
        "企划",
    )
    
    def load_workbook(self, file_path: str = None, read_only: bool = False) -> None:
        """
        加载Excel工作簿
        
        Args:
            file_path: Excel文件路径
            read_only: 是否只读模式
        """
        if file_path:
            self.file_path = file_path
        
        if not self.file_path:
            raise ValueError("未指定Excel文件路径")
        
        path = validate_path(self.file_path)
        
        if not os.path.exists(path):
            raise FileNotFoundError(f"Excel文件不存在: {path}")
        
        self.workbook = load_workbook(path, read_only=read_only)
        logger.info("成功加载Excel文件: %s", path)
    
    def set_sheet(self, sheet_name: str = None, sheet_index: int = 0) -> None:
        """
        设置活动工作表
        
        Args:
            sheet_name: 工作表名称
            sheet_index: 工作表索引（当sheet_name为空时使用）
        """
        if self.workbook is None:
            raise ValueError("请先加载工作簿")
        
        if sheet_name:
            if sheet_name not in self.workbook.sheetnames:
                raise ValueError(f"工作表 '{sheet_name}' 不存在")
            self.sheet = self.workbook[sheet_name]
        else:
            self.sheet = self.workbook.worksheets[sheet_index]
        
        logger.info("设置活动工作表: %s", self.sheet.title)
    
    def read_cell_value(self, row: int, column: Union[int, str]) -> Any:
        """
        读取单元格值
        
        Args:
            row: 行号（从1开始）
            column: 列号或列名
            
        Returns:
            单元格值
        """
        if self.sheet is None:
            raise ValueError("请先设置工作表")
        
        if isinstance(column, str):
            cell = self.sheet[column + str(row)]
        else:
            cell = self.sheet.cell(row=row, column=column)
        
        return cell.value
    
    def read_row_values(self, row: int, start_column: int = 1, end_column: int = None) -> List[Any]:
        """
        读取整行数据
        
        Args:
            row: 行号
            start_column: 起始列
            end_column: 结束列（默认读取到最后一列有数据的单元格）
            
        Returns:
            行数据列表
        """
        if self.sheet is None:
            raise ValueError("请先设置工作表")
        
        if end_column is None:
            end_column = self.sheet.max_column
        
        values = []
        for col in range(start_column, end_column + 1):
            values.append(self.sheet.cell(row=row, column=col).value)
        
        return values
    
    def read_column_values(self, column: Union[int, str], 
                          start_row: int = 1, 
                          end_row: int = None) -> List[Any]:
        """
        读取整列数据
        
        Args:
            column: 列号或列名
            start_row: 起始行
            end_row: 结束行
            
        Returns:
            列数据列表
        """
        if self.sheet is None:
            raise ValueError("请先设置工作表")
        
        if isinstance(column, str):
            column_idx = ord(column.upper()) - ord('A') + 1
        else:
            column_idx = column
        
        if end_row is None:
            end_row = self.sheet.max_row
        
        values = []
        for row in range(start_row, end_row + 1):
            values.append(self.sheet.cell(row=row, column=column_idx).value)
        
        return values
    
    def read_range(self, start_row: int, start_col: int, 
                   end_row: int, end_col: int) -> List[List[Any]]:
        """
        读取矩形区域数据
        
        Args:
            start_row: 起始行
            start_col: 起始列
            end_row: 结束行
            end_col: 结束列
            
        Returns:
            二维数据列表
        """
        if self.sheet is None:
            raise ValueError("请先设置工作表")
        
        data = []
        for row in range(start_row, end_row + 1):
            row_data = []
            for col in range(start_col, end_col + 1):
                row_data.append(self.sheet.cell(row=row, column=col).value)
            data.append(row_data)
        
        return data
    
    def find_cell_by_keyword(self, keyword: str, 
                            start_row: int = 1,
                            start_col: int = 1) -> Optional[tuple]:
        """
        按关键字查找单元格
        
        Args:
            keyword: 搜索关键字
            start_row: 起始行
            start_col: 起始列
            
        Returns:
            (row, column) 元组，未找到返回None
        """
        if self.sheet is None:
            raise ValueError("请先设置工作表")
        
        for row in range(start_row, self.sheet.max_row + 1):
            for col in range(start_col, self.sheet.max_column + 1):
                cell_value = self.sheet.cell(row=row, column=col).value
                if cell_value and keyword in str(cell_value):
                    return (row, col)
        
        return None
    
    def clean_numeric_value(self, value: Any, default: float = 0.0) -> float:
        """
        清洗数值类型数据
        
        Args:
            value: 原始值
            default: 默认值
            
        Returns:
            清洗后的数值
        """
        if value is None:
            return default
        
        # 处理字符串
        if isinstance(value, str):
            # 移除常见格式符号
            value = value.strip()
            value = value.replace(',', '').replace(' ', '')
            value = value.replace('￥', '').replace('$', '')
            value = value.replace('元', '').replace('%', '')
            
            if value == '' or value == '-':
                return default
            
            try:
                return float(value)
            except ValueError:
                return default
        
        # 处理数值类型
        if isinstance(value, (int, float)):
            return float(value)
        
        return default
    
    def clean_data_row(self, row_data: List[Any], 
                       numeric_columns: List[int] = None) -> Dict[str, Any]:
        """
        清洗单行数据
        
        Args:
            row_data: 行数据列表
            numeric_columns: 需要转换为数值的列索引列表
            
        Returns:
            清洗后的数据字典
        """
        cleaned = {}
        
        for idx, value in enumerate(row_data):
            col_idx = idx + 1  # 列索引从1开始
            
            if numeric_columns and col_idx in numeric_columns:
                cleaned[f'col_{col_idx}'] = self.clean_numeric_value(value)
            else:
                cleaned[f'col_{col_idx}'] = str(value) if value is not None else ''
        
        return cleaned

    def read_excel(
        self, file_path: str = None, data_only: bool = True
    ) -> Dict[str, List[List[Any]]]:
        """
        读取 Excel 全部工作表原始数据

        Args:
            file_path: Excel 文件路径

        Returns:
            dict: {工作表名: [[row values], ...]}
        """
        if file_path:
            self.file_path = file_path

        if not self.file_path:
            raise ValueError("未指定Excel文件路径")

        path = validate_path(self.file_path)

        if not os.path.exists(path):
            raise FileNotFoundError(f"Excel文件不存在: {path}")

        self.workbook = load_workbook(path, read_only=True, data_only=data_only)

        data = {}
        for worksheet in self.workbook.worksheets:
            rows = []
            for row in worksheet.iter_rows(values_only=True):
                rows.append(list(row))
            data[worksheet.title] = rows

        self.close()
        return data

    def clean_data(self, workbook_data: Dict[str, List[List[Any]]]) -> Dict[str, Any]:
        """
        清洗 Excel 原始数据并归一化为系统可用格式

        该方法优先兼容项目内置模板的“基础数据”工作表格式，也兼容首列为字段名、
        次列为金额的通用表格结构。

        Args:
            workbook_data: read_excel 返回的原始工作簿数据

        Returns:
            dict: 归一化后的财务数据
        """
        label_values = self._extract_label_values(workbook_data)
        legacy_values = self._extract_legacy_workbook_data(workbook_data)

        for key, value in legacy_values.items():
            if key in {
                "revenue",
                "total_income",
                "total_expenses",
                "main_cost",
                "sales_expense",
                "management_expense",
                "finance_expense",
                "surcharge_expense",
                "total_wages",
                "entertainment_expense",
                "advertising_expense",
                "welfare_expense",
                "union_expense",
                "education_expense",
                "donation_expense",
                "rd_expense",
                "sales_amount",
                "accounting_profit",
                "output_tax",
                "input_tax",
                "input_tax_transfer",
                "carryforward_input_tax",
                "vat_payable",
            }:
                label_values[key] = value
            elif key not in label_values or not label_values.get(key):
                label_values[key] = value

        revenue = label_values.get("revenue", 0.0)
        additional_income = (
            label_values.get("other_business_income", 0.0)
            + label_values.get("other_gains", 0.0)
        )
        total_income = label_values.get("total_income", revenue + additional_income)
        if revenue and additional_income and total_income < revenue:
            total_income = revenue + additional_income
        total_expenses = label_values.get("total_expenses")

        if not total_expenses:
            total_expenses = sum(
                label_values.get(key, 0.0)
                for key in [
                    "main_cost",
                    "sales_expense",
                    "management_expense",
                    "finance_expense",
                    "surcharge_expense",
                ]
            )

        accounting_profit = label_values.get("accounting_profit")
        if accounting_profit is None:
            accounting_profit = 0.0

        if not total_expenses:
            derived_expenses = revenue - accounting_profit
            total_expenses = derived_expenses if derived_expenses > 0 else 0.0

        if not accounting_profit and total_income:
            accounting_profit = total_income - total_expenses

        normalized = {
            "revenue": revenue,
            "total_wages": label_values.get("total_wages", 0.0),
            "accounting_profit": accounting_profit,
            "income": {"total": total_income},
            "expenses": {"total": total_expenses},
            "sales": {
                "amount": label_values.get("sales_amount", revenue or total_income)
            },
            "purchases": {"amount": label_values.get("purchases_amount", 0.0)},
            "entertainment_expense": {
                "amount": label_values.get("entertainment_expense", 0.0)
            },
            "advertising_expense": {
                "amount": label_values.get("advertising_expense", 0.0),
                "carryover": 0.0,
            },
            "welfare_expense": {"amount": label_values.get("welfare_expense", 0.0)},
            "union_expense": {"amount": label_values.get("union_expense", 0.0)},
            "education_expense": {
                "amount": label_values.get("education_expense", 0.0),
                "carryover": 0.0,
            },
            "donation_expense": {
                "amount": label_values.get("donation_expense", 0.0),
                "carryover": 0.0,
            },
            "rd_expense": {"amount": label_values.get("rd_expense", 0.0)},
        }

        for key in [
            "output_tax",
            "input_tax",
            "input_tax_transfer",
            "carryforward_input_tax",
            "vat_payable",
        ]:
            if key in label_values and label_values[key] is not None:
                normalized[key] = label_values[key]

        advertising_review = self._extract_legacy_advertising_review(
            workbook_data,
            booked_expense_amount=normalized["advertising_expense"]["amount"],
        )
        if advertising_review:
            normalized["advertising_review"] = advertising_review

        logger.info("Excel 财务数据清洗完成")
        return normalized

    def _extract_label_values(
        self, workbook_data: Dict[str, List[List[Any]]]
    ) -> Dict[str, float]:
        """从多工作表数据中提取“标签 -> 数值”键值对"""
        result = {}

        for rows in workbook_data.values():
            for row in rows:
                if not row:
                    continue

                label_candidates = []

                if len(row) > 0 and isinstance(row[0], str) and row[0].strip():
                    label_candidates.append((row[0].strip(), row[1:]))
                if len(row) > 1 and isinstance(row[1], str) and row[1].strip():
                    label_candidates.append((row[1].strip(), row[2:]))

                for label, value_cells in label_candidates:
                    numeric_value = self._find_numeric_in_row(value_cells)
                    if numeric_value is None:
                        continue

                    for normalized_key, aliases in self.LABEL_ALIASES.items():
                        if label in aliases and normalized_key not in result:
                            result[normalized_key] = numeric_value
                            break

        return result

    def _extract_legacy_workbook_data(
        self, workbook_data: Dict[str, List[List[Any]]]
    ) -> Dict[str, float]:
        """兼容历史税金底稿与科目余额表结构"""
        merged = {}
        for source in (
            self._extract_legacy_tax_summary(workbook_data),
            self._extract_legacy_trial_balance_values(workbook_data),
            self._extract_legacy_invoice_summary(workbook_data),
        ):
            for key, value in source.items():
                if value:
                    merged[key] = value
        return merged

    def _extract_legacy_tax_summary(
        self, workbook_data: Dict[str, List[List[Any]]]
    ) -> Dict[str, float]:
        """从税金计提表中提取增值税核心数据"""
        mapping = {
            "销项税额": "output_tax",
            "进项税额": "input_tax",
            "进项税额转出": "input_tax_transfer",
            "上期留抵税额": "carryforward_input_tax",
            "应交增值税": "vat_payable",
        }
        extracted = {}

        for sheet_name, rows in workbook_data.items():
            if "税金计提表" not in sheet_name:
                continue

            for row in rows:
                if len(row) < 2 or not isinstance(row[0], str):
                    continue

                label = row[0].strip()
                numeric_value = self.clean_numeric_value(row[1], default=None)
                if numeric_value is None:
                    continue

                for source_label, target_key in mapping.items():
                    if label.startswith(source_label) and target_key not in extracted:
                        extracted[target_key] = numeric_value

        return extracted

    def _extract_legacy_invoice_summary(
        self, workbook_data: Dict[str, List[List[Any]]]
    ) -> Dict[str, float]:
        """从按税率（征收率）统计表中提取含税销售额"""
        for sheet_name, rows in workbook_data.items():
            if "按税率" not in sheet_name:
                continue

            for row in rows:
                if len(row) < 13 or row[1] != "合计":
                    continue

                return {
                    "sales_amount": self.clean_numeric_value(row[11], default=0.0),
                    "output_tax": self.clean_numeric_value(row[12], default=0.0),
                }

        return {}

    def _extract_legacy_trial_balance_values(
        self, workbook_data: Dict[str, List[List[Any]]]
    ) -> Dict[str, float]:
        """从科目余额表结构中提取收入、费用和调整项目"""
        extracted = {
            "revenue": 0.0,
            "other_business_income": 0.0,
            "other_gains": 0.0,
            "main_cost": 0.0,
            "sales_expense": 0.0,
            "management_expense": 0.0,
            "finance_expense": 0.0,
            "surcharge_expense": 0.0,
            "total_wages": 0.0,
            "entertainment_expense": 0.0,
            "advertising_expense": 0.0,
            "welfare_expense": 0.0,
            "union_expense": 0.0,
            "education_expense": 0.0,
            "donation_expense": 0.0,
            "rd_expense": 0.0,
            "accounting_profit": 0.0,
        }

        period_sheets = self._get_legacy_period_sheets(workbook_data)
        target_sheet_names = set(self._detect_current_period_sheets(workbook_data))
        relevant_sheets = [
            sheet_info
            for sheet_info in period_sheets
            if sheet_info["name"] in target_sheet_names
        ]
        if not relevant_sheets and period_sheets:
            relevant_sheets = [period_sheets[-1]]

        category_candidates = {
            "total_wages": [],
            "entertainment_expense": [],
            "advertising_expense": [],
            "welfare_expense": [],
            "union_expense": [],
            "education_expense": [],
            "donation_expense": [],
            "rd_expense": [],
        }

        for sheet_info in period_sheets:
            rows = sheet_info["rows"]
            is_target_sheet = sheet_info["name"] in target_sheet_names or (
                len(relevant_sheets) == 1
                and relevant_sheets[0]["name"] == sheet_info["name"]
            )

            for row in rows:
                if len(row) < 11:
                    continue

                account_name = row[1]
                if not isinstance(account_name, str) or not account_name.strip():
                    continue

                account_code = str(row[0]).strip() if row[0] is not None else ""
                book_name = str(row[2]).strip() if row[2] is not None else ""
                account_name = account_name.strip()
                period_debit = self.clean_numeric_value(row[5], default=0.0)
                period_credit = self.clean_numeric_value(row[6], default=0.0)
                cumulative_debit = self.clean_numeric_value(row[7], default=0.0)
                ending_direction = str(row[9]).strip() if row[9] else ""
                ending_amount = self.clean_numeric_value(row[10], default=0.0)

                if is_target_sheet and account_name == "主营业务收入":
                    extracted["revenue"] += period_credit
                elif is_target_sheet and account_name == "其他业务收入":
                    extracted["other_business_income"] += period_credit
                elif is_target_sheet and account_name == "其他收益":
                    extracted["other_gains"] += period_credit
                elif is_target_sheet and account_name == "主营业务成本":
                    extracted["main_cost"] += period_debit
                elif is_target_sheet and account_name == "销售费用":
                    extracted["sales_expense"] += period_debit
                elif is_target_sheet and account_name == "管理费用":
                    extracted["management_expense"] += period_debit
                elif is_target_sheet and account_name == "财务费用":
                    extracted["finance_expense"] += period_debit
                elif is_target_sheet and account_name == "税金及附加":
                    extracted["surcharge_expense"] += period_debit
                elif is_target_sheet and account_name == "本年利润":
                    extracted["accounting_profit"] += (
                        ending_amount if ending_direction == "贷" else -ending_amount
                    )

                candidate_key = self._match_legacy_adjustment_category(account_name)
                if not candidate_key:
                    continue

                category_candidates[candidate_key].append(
                    {
                        "account_code": account_code,
                        "account_name": account_name,
                        "book_name": book_name,
                        "sheet_name": sheet_info["name"],
                        "month": sheet_info["month"] or 0,
                        "is_target_sheet": is_target_sheet,
                        "period_amount": period_debit,
                        "cumulative_amount": cumulative_debit,
                    }
                )

        for key in category_candidates:
            period_amount = self._sum_legacy_leaf_amounts(
                [
                    candidate
                    for candidate in category_candidates[key]
                    if candidate["is_target_sheet"]
                ],
                "period_amount",
            )
            cumulative_amount = self._sum_latest_legacy_cumulative_amounts(
                category_candidates[key]
            )

            if period_amount:
                extracted[key] = period_amount
            elif cumulative_amount:
                extracted[key] = cumulative_amount

        if extracted["revenue"] and (
            extracted["other_business_income"] or extracted["other_gains"]
        ):
            extracted["total_income"] = (
                extracted["revenue"]
                + extracted["other_business_income"]
                + extracted["other_gains"]
            )

        total_expenses = sum(
            extracted[key]
            for key in [
                "main_cost",
                "sales_expense",
                "management_expense",
                "finance_expense",
                "surcharge_expense",
            ]
        )
        if total_expenses:
            extracted["total_expenses"] = total_expenses
            if not extracted["accounting_profit"] and extracted.get("total_income"):
                extracted["accounting_profit"] = (
                    extracted["total_income"] - total_expenses
                )

        return extracted

    def _match_legacy_adjustment_category(self, account_name: str) -> Optional[str]:
        """匹配科目余额表中的纳税调整相关科目类别"""
        if account_name.endswith("_工资_员工工资") and not account_name.startswith(
            "应付职工薪酬"
        ):
            return "total_wages"

        if not account_name.startswith(("销售费用", "管理费用", "研发费用")):
            return None

        if "招待费" in account_name:
            return "entertainment_expense"
        if any(keyword in account_name for keyword in self.LEGACY_ADVERTISING_KEYWORDS):
            return "advertising_expense"
        if "职工福利" in account_name:
            return "welfare_expense"
        if "工会经费" in account_name:
            return "union_expense"
        if "教育经费" in account_name:
            return "education_expense"
        if "捐赠" in account_name:
            return "donation_expense"
        if "研发" in account_name:
            return "rd_expense"
        return None

    def _extract_legacy_advertising_review(
        self, workbook_data: Dict[str, List[List[Any]]], booked_expense_amount: float
    ) -> Dict[str, Any]:
        """提取广告合同人工复核预警数据"""
        contract_candidates = self._extract_legacy_contract_advertising_candidates(
            workbook_data
        )
        ledger_entries = self._extract_legacy_advertising_ledger_entries(workbook_data)

        if not contract_candidates and not ledger_entries:
            return {}

        contract_total = round(
            sum(item.get("contract_amount", 0.0) for item in contract_candidates), 2
        )
        main_cost_related_amount = round(
            sum(
                item.get("cumulative_amount", 0.0)
                for item in ledger_entries
                if item.get("category") == "main_cost_related"
            ),
            2,
        )
        difference_amount = round(contract_total - float(booked_expense_amount or 0), 2)

        return {
            "contract_candidate_count": len(contract_candidates),
            "contract_candidate_total": contract_total,
            "booked_expense_amount": round(float(booked_expense_amount or 0), 2),
            "difference_amount": difference_amount,
            "main_cost_related_amount": main_cost_related_amount,
            "needs_manual_review": bool(contract_candidates)
            and difference_amount > 0,
            "contracts": contract_candidates,
            "ledger_entries": ledger_entries,
            "summary_text": (
                f"合同台账候选 {len(contract_candidates)} 笔，合同总额 "
                f"RMB {contract_total:,.2f}；当前账内广告费口径 "
                f"RMB {float(booked_expense_amount or 0):,.2f}。"
            ),
        }

    def _extract_legacy_contract_advertising_candidates(
        self, workbook_data: Dict[str, List[List[Any]]]
    ) -> List[Dict[str, Any]]:
        """从合同台账中提取广告/企划推广候选合同"""
        candidates = []

        for sheet_name, rows in workbook_data.items():
            if "合同台账" not in sheet_name:
                continue

            header_index = None
            headers = None
            for idx, row in enumerate(rows):
                if len(row) > 1 and row[0] == "序号" and row[1] == "标题":
                    header_index = idx
                    headers = [
                        str(value).strip() if value is not None else ""
                        for value in row
                    ]
                    break

            if header_index is None or not headers:
                continue

            for row in rows[header_index + 1 :]:
                if not row or all(value in (None, "") for value in row):
                    continue

                record = {
                    headers[i]: row[i]
                    for i in range(min(len(headers), len(row)))
                    if headers[i]
                }
                if not self._is_legacy_contract_advertising_candidate(record):
                    continue

                contract_amount = self.clean_numeric_value(
                    record.get("合同总金额"), default=0.0
                )
                accrued_amount = self.clean_numeric_value(
                    record.get("已计提金额"), default=0.0
                )
                amortized_amount = self.clean_numeric_value(
                    record.get("已摊销金额"), default=0.0
                )
                invoice_amount = self.clean_numeric_value(
                    record.get("到票金额"), default=0.0
                )
                paid_amount = self.clean_numeric_value(
                    record.get("已付金额"), default=0.0
                )

                candidates.append(
                    {
                        "sheet_name": sheet_name,
                        "approval_date": self._format_legacy_date(
                            record.get("审批完成日期")
                        ),
                        "company_name": self._stringify_legacy_value(
                            record.get("归属成本公司")
                        ),
                        "department_name": self._stringify_legacy_value(
                            record.get("归属成本部门")
                        ),
                        "vendor_name": self._stringify_legacy_value(
                            record.get("供应商名称")
                        ),
                        "business_type": self._stringify_legacy_value(
                            record.get("业务类型")
                        ),
                        "expense_item": self._stringify_legacy_value(
                            record.get("费用项")
                        ),
                        "contract_amount": contract_amount,
                        "is_accrued": self._stringify_legacy_value(
                            record.get("合同是否计提")
                        ),
                        "is_amortized": self._stringify_legacy_value(
                            record.get("合同是否摊销")
                        ),
                        "accrued_amount": accrued_amount,
                        "amortized_amount": amortized_amount,
                        "invoice_amount": invoice_amount,
                        "paid_amount": paid_amount,
                        "title": self._stringify_legacy_value(record.get("标题")),
                        "warning": self._build_legacy_contract_warning(
                            record,
                            accrued_amount=accrued_amount,
                            amortized_amount=amortized_amount,
                            invoice_amount=invoice_amount,
                            paid_amount=paid_amount,
                        ),
                    }
                )

        return candidates

    def _is_legacy_contract_advertising_candidate(
        self, record: Dict[str, Any]
    ) -> bool:
        """判断合同台账记录是否属于广告/企划推广候选"""
        haystack = " ".join(
            self._stringify_legacy_value(record.get(field))
            for field in ["标题", "供应商名称", "业务类型", "费用项"]
        )
        return any(
            keyword in haystack for keyword in self.LEGACY_CONTRACT_ADVERTISING_KEYWORDS
        )

    def _build_legacy_contract_warning(
        self,
        record: Dict[str, Any],
        accrued_amount: float,
        amortized_amount: float,
        invoice_amount: float,
        paid_amount: float,
    ) -> str:
        """生成合同台账候选的预警文案"""
        is_accrued = self._stringify_legacy_value(record.get("合同是否计提"))
        is_amortized = self._stringify_legacy_value(record.get("合同是否摊销"))

        if (
            is_accrued == "否"
            and is_amortized == "否"
            and accrued_amount == 0
            and amortized_amount == 0
            and invoice_amount == 0
            and paid_amount == 0
        ):
            return "未计提/未摊销/未到票，暂不并入广告费"

        return "需人工确认是否已形成可税前扣除费用"

    def _extract_legacy_advertising_ledger_entries(
        self, workbook_data: Dict[str, List[List[Any]]]
    ) -> List[Dict[str, Any]]:
        """提取账内广告/企划相关科目，供人工复核"""
        entries = []
        for sheet_info in self._get_legacy_period_sheets(workbook_data):
            for row_index, row in enumerate(sheet_info["rows"], start=1):
                if len(row) < 11:
                    continue

                account_name = row[1]
                if not isinstance(account_name, str) or not account_name.strip():
                    continue
                if not account_name.startswith(("销售费用", "管理费用", "主营业务成本")):
                    continue

                if not any(
                    keyword in account_name
                    for keyword in (
                        *self.LEGACY_ADVERTISING_KEYWORDS,
                        "广告牌维保费用",
                    )
                ):
                    continue

                entries.append(
                    {
                        "sheet_name": sheet_info["name"],
                        "row_index": row_index,
                        "account_code": self._stringify_legacy_value(row[0]),
                        "account_name": account_name.strip(),
                        "book_name": self._stringify_legacy_value(row[2]),
                        "period_amount": self.clean_numeric_value(row[5], default=0.0),
                        "period_credit": self.clean_numeric_value(
                            row[6], default=0.0
                        ),
                        "cumulative_amount": self.clean_numeric_value(
                            row[7], default=0.0
                        ),
                        "cumulative_credit": self.clean_numeric_value(
                            row[8], default=0.0
                        ),
                        "category": (
                            "main_cost_related"
                            if account_name.startswith("主营业务成本")
                            else "advertising_expense"
                        ),
                    }
                )

        return entries

    def _format_legacy_date(self, value: Any) -> str:
        """格式化 Excel 日期值"""
        if hasattr(value, "strftime"):
            return value.strftime("%Y-%m-%d")
        return self._stringify_legacy_value(value)

    def _stringify_legacy_value(self, value: Any) -> str:
        """将 Excel 单元格值转换为稳定字符串"""
        if value is None:
            return ""
        return str(value).strip()

    def _sum_legacy_leaf_amounts(
        self, candidates: List[Dict[str, Any]], amount_key: str
    ) -> float:
        """汇总叶子科目金额，避免父子科目重复累计"""
        filtered = self._filter_legacy_leaf_candidates(candidates, amount_key)
        return sum(candidate.get(amount_key, 0.0) or 0.0 for candidate in filtered)

    def _sum_latest_legacy_cumulative_amounts(
        self, candidates: List[Dict[str, Any]]
    ) -> float:
        """按账簿+科目取截至征期最后一张月表的累计金额"""
        latest_by_account = {}
        for candidate in sorted(
            candidates,
            key=lambda item: (
                item.get("month", 0),
                item.get("sheet_name", ""),
                item.get("account_code", ""),
            ),
        ):
            cumulative_amount = candidate.get("cumulative_amount", 0.0) or 0.0
            if not cumulative_amount:
                continue

            dedupe_key = (
                candidate.get("book_name", ""),
                candidate.get("account_code", ""),
            )
            latest_by_account[dedupe_key] = candidate

        return self._sum_legacy_leaf_amounts(
            list(latest_by_account.values()),
            "cumulative_amount",
        )

    def _filter_legacy_leaf_candidates(
        self, candidates: List[Dict[str, Any]], amount_key: str
    ) -> List[Dict[str, Any]]:
        """剔除同一账簿下已被明细科目覆盖的父级科目"""
        non_zero_candidates = [
            candidate
            for candidate in candidates
            if candidate.get(amount_key, 0.0) not in (None, 0, 0.0)
        ]
        account_keys = {
            (candidate.get("book_name", ""), candidate.get("account_code", ""))
            for candidate in non_zero_candidates
            if candidate.get("account_code")
        }
        parent_keys = set()

        for book_name, account_code in account_keys:
            for other_book, other_code in account_keys:
                if other_book != book_name or other_code == account_code:
                    continue
                if other_code.startswith(account_code):
                    parent_keys.add((book_name, account_code))
                    break

        return [
            candidate
            for candidate in non_zero_candidates
            if (
                candidate.get("book_name", ""),
                candidate.get("account_code", ""),
            )
            not in parent_keys
        ]

    def _get_legacy_period_sheets(
        self, workbook_data: Dict[str, List[List[Any]]]
    ) -> List[Dict[str, Any]]:
        """获取历史账簿中的月度余额表，并按月份排序"""
        period_sheets = []
        for name, rows in workbook_data.items():
            if "税" in name:
                continue
            if not any(keyword in name for keyword in self.LEGACY_MONTH_SHEET_KEYWORDS):
                continue
            if not self._looks_like_legacy_balance_sheet(rows):
                continue

            period_sheets.append(
                {
                    "name": name,
                    "rows": rows,
                    "month": self._extract_sheet_month(name),
                }
            )

        return sorted(
            period_sheets,
            key=lambda item: (item["month"] or 0, item["name"]),
        )

    def _looks_like_legacy_balance_sheet(self, rows: List[List[Any]]) -> bool:
        """判断工作表是否像历史科目余额表"""
        has_explicit_header = any(
            len(row) > 1 and row[0] == "科目编码" and row[1] == "科目名称"
            for row in rows
        )
        if has_explicit_header:
            return True

        sample_matches = 0
        for row in rows[:50]:
            if len(row) < 11:
                continue
            account_code = row[0]
            account_name = row[1]
            ending_direction = row[9]
            if (
                isinstance(account_code, str)
                and account_code.strip().isdigit()
                and isinstance(account_name, str)
                and account_name.strip()
                and ending_direction in ("借", "贷", "平")
            ):
                sample_matches += 1
                if sample_matches >= 3:
                    return True

        return False

    def _extract_sheet_month(self, sheet_name: str) -> Optional[int]:
        """从工作表名称中提取月份"""
        match = re.search(r"(\d{1,2})月", sheet_name)
        if match:
            return int(match.group(1))
        return None

    def _detect_current_period_sheets(
        self, workbook_data: Dict[str, List[List[Any]]]
    ) -> List[str]:
        """根据文件名优先定位当前征期的科目余额表页"""
        period_sheets = self._get_legacy_period_sheets(workbook_data)
        month_match = re.search(r"(\d{1,2})月", Path(self.file_path or "").stem)

        if month_match:
            month = int(month_match.group(1))
            matched = [
                sheet_info["name"]
                for sheet_info in period_sheets
                if sheet_info["month"] == month
            ]
            if matched:
                return matched

        if period_sheets:
            latest_month = max(sheet_info["month"] or 0 for sheet_info in period_sheets)
            matched = [
                sheet_info["name"]
                for sheet_info in period_sheets
                if (sheet_info["month"] or 0) == latest_month
            ]
            if matched:
                return matched

        return [sheet_info["name"] for sheet_info in period_sheets]

    def _find_numeric_in_row(self, cells: List[Any]) -> Optional[float]:
        """在一行数据中找出第一个有效数字"""
        for cell in cells:
            if cell is None or cell == "":
                continue
            if is_numeric(cell):
                return self.clean_numeric_value(cell, default=0.0)
        return None
    
    def extract_financial_data(self,
                              mapping: Dict[str, str],
                              data_row: int = None) -> Dict[str, float]:
        """
        提取财务数据
        
        Args:
            mapping: 字段映射字典，格式为 {'字段名': '单元格地址'} 或 {'字段名': (行, 列)}
            data_row: 数据所在行（用于只有列名的情况）
            
        Returns:
            财务数据字典
        """
        if self.sheet is None:
            raise ValueError("请先设置工作表")
        
        result = {}
        
        for field_name, location in mapping.items():
            if isinstance(location, str):
                # 单元格地址格式，如 'B5'
                if len(location) > 1 and location[0].isalpha():
                    col = location[0].upper()
                    row = int(location[1:])
                    value = self.sheet[f'{col}{row}'].value
                else:
                    # 只有列名格式
                    if data_row is None:
                        raise ValueError(f"字段 '{field_name}' 只指定了列名，需要提供 data_row")
                    col = int(location)
                    value = self.sheet.cell(row=data_row, column=col).value
            elif isinstance(location, tuple):
                # (行, 列) 元组格式
                row, col = location
                value = self.sheet.cell(row=row, column=col).value
            else:
                raise ValueError(f"无效的位置格式: {location}")
            
            result[field_name] = self.clean_numeric_value(value)
        
        return result
    
    def validate_data(self, data: Dict[str, Any], 
                     required_fields: List[str] = None,
                     numeric_fields: List[str] = None) -> Dict[str, Any]:
        """
        验证数据
        
        Args:
            data: 待验证数据
            required_fields: 必填字段列表
            numeric_fields: 数值字段列表
            
        Returns:
            验证结果字典
        """
        result = {
            'valid': True,
            'errors': [],
            'warnings': []
        }
        
        # 检查必填字段
        if required_fields:
            for field in required_fields:
                if field not in data or data[field] is None:
                    result['errors'].append(f"缺少必填字段: {field}")
                    result['valid'] = False
        
        # 检查数值字段
        if numeric_fields:
            for field in numeric_fields:
                if field in data and data[field] is not None:
                    if not is_numeric(data[field]):
                        result['warnings'].append(f"字段 '{field}' 不是有效数值: {data[field]}")
        
        return result
    
    def close(self) -> None:
        """
        关闭工作簿
        """
        if self.workbook:
            self.workbook.close()
            self.workbook = None
            self.sheet = None
            logger.info("工作簿已关闭")
    
    def __enter__(self):
        """上下文管理器入口"""
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.close()
        return False
