# -*- coding: utf-8 -*-
"""
工作表填充模块
提供税务底稿自动填充功能
"""

import os
from decimal import Decimal
from typing import Dict, Any, List, Optional, Union
from pathlib import Path
from datetime import datetime
import logging
import shutil

try:
    from openpyxl import load_workbook, Workbook
    from openpyxl.utils import get_column_letter
    from openpyxl.styles import Font, Alignment, Border, Side, PatternFill, numbers
    from openpyxl.comments import Comment
except ImportError:
    raise ImportError("请安装 openpyxl: pip install openpyxl")

from tax_core.helpers import round_money, format_number, validate_path


logger = logging.getLogger(__name__)


class FillWorksheet:
    """
    工作表填充类
    负责将计算结果填充到Excel底稿模板
    """

    # 默认样式配置
    DEFAULT_STYLES = {
        "header_font": Font(bold=True, size=11),
        "normal_font": Font(size=10),
        "title_font": Font(bold=True, size=14),
        "number_format": "#,##0.00",
        "percent_format": "0.00%",
        "thin_border": Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        ),
        "header_fill": PatternFill(
            start_color="D9E1F2", end_color="D9E1F2", fill_type="solid"
        ),
        "highlight_fill": PatternFill(
            start_color="FFFF00", end_color="FFFF00", fill_type="solid"
        ),
        "center_alignment": Alignment(
            horizontal="center", vertical="center", wrap_text=True
        ),
        "left_alignment": Alignment(
            horizontal="left", vertical="center", wrap_text=True
        ),
        "right_alignment": Alignment(horizontal="right", vertical="center"),
    }

    def __init__(self, template_path: str = None):
        """
        初始化工作表填充器

        Args:
            template_path: Excel模板文件路径
        """
        self.template_path = template_path
        self.workbook = None
        self.output_path = None
        self.change_log = []

    def load_template(self, template_path: str = None) -> None:
        """
        加载Excel模板

        Args:
            template_path: 模板文件路径
        """
        if template_path:
            self.template_path = template_path

        if not self.template_path:
            raise ValueError("未指定模板文件路径")

        path = validate_path(self.template_path)

        if not os.path.exists(path):
            raise FileNotFoundError(f"模板文件不存在: {path}")

        self.workbook = load_workbook(path)
        logger.info("成功加载模板文件: %s", path)

    def create_new_workbook(self) -> None:
        """
        创建新的工作簿
        """
        self.workbook = Workbook()
        self.change_log = []
        logger.info("创建新工作簿")

    def get_change_log(self) -> List[Dict[str, Any]]:
        """获取工作簿写入变更日志"""
        return list(self.change_log)

    def _write_cell_value(
        self, sheet, row: int, column: int, value: Any, source: str = ""
    ):
        """写入单元格并记录变更"""
        cell = sheet.cell(row=row, column=column)
        old_value = cell.value

        if isinstance(value, Decimal):
            normalized_value = float(value)
        else:
            normalized_value = value

        cell.value = normalized_value
        new_value = cell.value

        if old_value != new_value:
            self.change_log.append(
                {
                    "sheet_name": sheet.title,
                    "cell": cell.coordinate,
                    "old_value": old_value,
                    "new_value": new_value,
                    "source": source or "write",
                }
            )

        return cell

    def set_cell_value(
        self,
        sheet_name: str,
        cell_address: str,
        value: Any,
        number_format: str = None,
        font: Font = None,
        alignment: Alignment = None,
        border: Border = None,
        fill: PatternFill = None,
        comment: str = None,
    ) -> None:
        """
        设置单元格值和样式

        Args:
            sheet_name: 工作表名称
            cell_address: 单元格地址
            value: 单元格值
            number_format: 数字格式
            font: 字体样式
            alignment: 对齐方式
            border: 边框样式
            fill: 填充样式
            comment: 批注内容
        """
        if self.workbook is None:
            raise ValueError("请先加载或创建工作簿")

        if sheet_name not in self.workbook.sheetnames:
            raise ValueError(f"工作表 '{sheet_name}' 不存在")

        sheet = self.workbook[sheet_name]
        target_cell = sheet[cell_address]
        cell = self._write_cell_value(
            sheet,
            row=target_cell.row,
            column=target_cell.column,
            value=value,
            source=f"set_cell_value:{sheet_name}",
        )

        # 设置数字格式
        if number_format:
            cell.number_format = number_format
        elif isinstance(value, (int, float, Decimal)):
            cell.number_format = self.DEFAULT_STYLES["number_format"]

        # 设置样式
        if font:
            cell.font = font
        if alignment:
            cell.alignment = alignment
        if border:
            cell.border = border
        if fill:
            cell.fill = fill

        # 添加批注
        if comment:
            cell.comment = Comment(comment, "系统自动生成")

    def fill_by_mapping(
        self,
        sheet_name: str,
        data: Dict[str, Any],
        mapping: Dict[str, str],
        apply_style: bool = True,
    ) -> None:
        """
        按映射关系批量填充数据

        Args:
            sheet_name: 工作表名称
            data: 数据字典
            mapping: 映射字典，格式为 {'字段名': '单元格地址'}
            apply_style: 是否应用默认样式
        """
        if self.workbook is None:
            raise ValueError("请先加载或创建工作簿")

        if sheet_name not in self.workbook.sheetnames:
            raise ValueError(f"工作表 '{sheet_name}' 不存在")

        for field_name, cell_address in mapping.items():
            if field_name in data:
                value = data[field_name]

                # 处理Decimal类型
                if isinstance(value, Decimal):
                    value = float(value)

                self.set_cell_value(
                    sheet_name=sheet_name,
                    cell_address=cell_address,
                    value=value,
                    number_format=self.DEFAULT_STYLES["number_format"]
                    if apply_style
                    else None,
                    alignment=self.DEFAULT_STYLES["right_alignment"]
                    if apply_style
                    else None,
                )

    def fill_tax_calculation(
        self,
        sheet_name: str,
        tax_result: Dict[str, Any],
        start_row: int = 1,
        start_col: int = 1,
    ) -> None:
        """
        填充税金计算结果

        Args:
            sheet_name: 工作表名称
            tax_result: 税金计算结果字典
            start_row: 起始行
            start_col: 起始列
        """
        if self.workbook is None:
            raise ValueError("请先加载或创建工作簿")

        if sheet_name not in self.workbook.sheetnames:
            # 如果工作表不存在，创建新的
            self.workbook.create_sheet(sheet_name)

        sheet = self.workbook[sheet_name]

        # 标题
        title_cell = self._write_cell_value(
            sheet, start_row, start_col, "税金计算底稿", source="tax_calculation.title"
        )
        title_cell.font = self.DEFAULT_STYLES["title_font"]
        sheet.merge_cells(
            start_row=start_row,
            start_column=start_col,
            end_row=start_row,
            end_column=start_col + 3,
        )

        current_row = start_row + 2

        # 增值税
        if "vat" in tax_result:
            vat = tax_result["vat"]
            section_cell = self._write_cell_value(
                sheet, current_row, start_col, "一、增值税", source="tax_calculation.section"
            )
            section_cell.font = self.DEFAULT_STYLES["header_font"]
            current_row += 1

            self._write_row(
                sheet,
                current_row,
                start_col,
                ["销项税额", float(vat.get("output_tax", 0)), "", ""],
            )
            current_row += 1
            self._write_row(
                sheet,
                current_row,
                start_col,
                ["进项税额", float(vat.get("input_tax", 0)), "", ""],
            )
            current_row += 1
            self._write_row(
                sheet,
                current_row,
                start_col,
                ["应纳增值税", float(vat.get("vat_payable", 0)), "", ""],
            )
            current_row += 2

        # 附加税
        if "surcharges" in tax_result:
            surcharges = tax_result["surcharges"]
            section_cell = self._write_cell_value(
                sheet, current_row, start_col, "二、附加税", source="tax_calculation.section"
            )
            section_cell.font = self.DEFAULT_STYLES["header_font"]
            current_row += 1

            self._write_row(
                sheet,
                current_row,
                start_col,
                [
                    "城建税",
                    float(surcharges.get("urban_construction_tax", 0)),
                    f"税率{surcharges.get('urban_construction_rate', 0):.2%}",
                    "",
                ],
            )
            current_row += 1
            self._write_row(
                sheet,
                current_row,
                start_col,
                ["教育费附加", float(surcharges.get("education_surcharge", 0)), "", ""],
            )
            current_row += 1
            self._write_row(
                sheet,
                current_row,
                start_col,
                [
                    "地方教育附加",
                    float(surcharges.get("local_education_surcharge", 0)),
                    "",
                    "",
                ],
            )
            current_row += 1
            self._write_row(
                sheet,
                current_row,
                start_col,
                ["附加税合计", float(surcharges.get("total_surcharge", 0)), "", ""],
            )
            current_row += 2

        # 企业所得税
        if "income_tax" in tax_result:
            income_tax = tax_result["income_tax"]
            section_cell = self._write_cell_value(
                sheet, current_row, start_col, "三、企业所得税", source="tax_calculation.section"
            )
            section_cell.font = self.DEFAULT_STYLES["header_font"]
            current_row += 1

            self._write_row(
                sheet,
                current_row,
                start_col,
                ["应纳税所得额", float(income_tax.get("taxable_income", 0)), "", ""],
            )
            current_row += 1
            self._write_row(
                sheet,
                current_row,
                start_col,
                [
                    "应纳企业所得税",
                    float(income_tax.get("tax_amount", 0)),
                    f"实际税率{income_tax.get('effective_rate', income_tax.get('tax_rate', 0)):.2%}",
                    "",
                ],
            )
            current_row += 2

        # 合计
        if "total_tax" in tax_result:
            label_cell = self._write_cell_value(
                sheet, current_row, start_col, "四、税金合计", source="tax_calculation.total"
            )
            label_cell.font = self.DEFAULT_STYLES["header_font"]
            value_cell = self._write_cell_value(
                sheet,
                current_row,
                start_col + 1,
                float(tax_result["total_tax"]),
                source="tax_calculation.total",
            )
            value_cell.font = self.DEFAULT_STYLES["header_font"]
            value_cell.number_format = self.DEFAULT_STYLES["number_format"]

    def fill_tax_adjustment(
        self,
        sheet_name: str,
        adjustment_result: Dict[str, Any],
        start_row: int = 1,
        start_col: int = 1,
    ) -> None:
        """
        填充纳税调整底稿

        Args:
            sheet_name: 工作表名称
            adjustment_result: 纳税调整计算结果
            start_row: 起始行
            start_col: 起始列
        """
        if self.workbook is None:
            raise ValueError("请先加载或创建工作簿")

        if sheet_name not in self.workbook.sheetnames:
            self.workbook.create_sheet(sheet_name)

        sheet = self.workbook[sheet_name]

        # 标题
        title_cell = self._write_cell_value(
            sheet, start_row, start_col, "纳税调整明细底稿", source="tax_adjustment.title"
        )
        title_cell.font = self.DEFAULT_STYLES["title_font"]
        sheet.merge_cells(
            start_row=start_row,
            start_column=start_col,
            end_row=start_row,
            end_column=start_col + 5,
        )

        current_row = start_row + 2

        # 表头
        headers = ["项目", "实际发生额", "扣除限额", "实际扣除额", "调整额", "调整类型"]
        self._write_row(sheet, current_row, start_col, headers, is_header=True)
        current_row += 1

        # 各调整项目
        adjustment_items = [
            ("entertainment_expense", "业务招待费"),
            ("advertising_expense", "广告费"),
            ("welfare_expense", "职工福利费"),
            ("union_expense", "工会经费"),
            ("education_expense", "职工教育经费"),
            ("donation_expense", "公益性捐赠"),
        ]

        for item_key, item_name in adjustment_items:
            if item_key in adjustment_result:
                item = adjustment_result[item_key]
                row_data = [
                    item_name,
                    float(item.get("actual_expense", 0)),
                    float(item.get("deduction_limit", 0)),
                    float(item.get("actual_deduction", item.get("deduction_limit", 0))),
                    float(item.get("adjustment", 0)),
                    item.get("adjustment_type", ""),
                ]
                self._write_row(sheet, current_row, start_col, row_data)
                current_row += 1

        # 研发费用加计扣除
        if "rd_deduction" in adjustment_result:
            rd = adjustment_result["rd_deduction"]
            row_data = [
                "研发费用加计扣除",
                float(rd.get("actual_rd_expense", 0)),
                "",
                float(rd.get("additional_deduction", 0)),
                float(-rd.get("additional_deduction", 0)),  # 负数表示调减
                "调减",
            ]
            self._write_row(sheet, current_row, start_col, row_data)
            current_row += 2

        # 汇总
        if "summary" in adjustment_result:
            summary = adjustment_result["summary"]
            label_cell = self._write_cell_value(
                sheet, current_row, start_col, "调整合计", source="tax_adjustment.summary"
            )
            label_cell.font = self.DEFAULT_STYLES["header_font"]
            amount_cell = self._write_cell_value(
                sheet,
                current_row,
                start_col + 4,
                float(summary.get("total_adjustment", 0)),
                source="tax_adjustment.summary",
            )
            amount_cell.font = self.DEFAULT_STYLES["header_font"]
            amount_cell.number_format = self.DEFAULT_STYLES["number_format"]
            self._write_cell_value(
                sheet,
                current_row,
                start_col + 5,
                summary.get("adjustment_type", ""),
                source="tax_adjustment.summary",
            )

    def _write_row(
        self, sheet, row: int, start_col: int, data: List[Any], is_header: bool = False
    ) -> None:
        """
        写入一行数据

        Args:
            sheet: 工作表对象
            row: 行号
            start_col: 起始列
            data: 数据列表
            is_header: 是否为表头行
        """
        for idx, value in enumerate(data):
            cell = self._write_cell_value(
                sheet,
                row=row,
                column=start_col + idx,
                value=value,
                source="row_write.header" if is_header else "row_write.data",
            )
            if isinstance(value, Decimal):
                cell.number_format = self.DEFAULT_STYLES["number_format"]
            elif isinstance(value, (int, float)) and not isinstance(value, bool):
                cell.number_format = self.DEFAULT_STYLES["number_format"]

            # 样式
            if is_header:
                cell.font = self.DEFAULT_STYLES["header_font"]
                cell.fill = self.DEFAULT_STYLES["header_fill"]
                cell.alignment = self.DEFAULT_STYLES["center_alignment"]
            else:
                cell.font = self.DEFAULT_STYLES["normal_font"]
                if isinstance(value, (int, float, Decimal)):
                    cell.alignment = self.DEFAULT_STYLES["right_alignment"]
                else:
                    cell.alignment = self.DEFAULT_STYLES["left_alignment"]

            cell.border = self.DEFAULT_STYLES["thin_border"]

    def add_summary_sheet(
        self,
        sheet_name: str,
        financial_data: Dict[str, Any],
        tax_result: Dict[str, Any],
        adjustment_result: Dict[str, Any],
    ) -> None:
        """
        添加汇总工作表

        Args:
            sheet_name: 工作表名称
            financial_data: 财务数据
            tax_result: 税金计算结果
            adjustment_result: 纳税调整结果
        """
        if self.workbook is None:
            raise ValueError("请先加载或创建工作簿")

        if sheet_name not in self.workbook.sheetnames:
            self.workbook.create_sheet(sheet_name)

        sheet = self.workbook[sheet_name]

        # 标题
        title_cell = self._write_cell_value(
            sheet, 1, 1, "税务底稿汇总报告", source="summary_sheet.title"
        )
        title_cell.font = self.DEFAULT_STYLES["title_font"]
        sheet.merge_cells("A1:D1")

        self._write_cell_value(
            sheet,
            2,
            1,
            f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            source="summary_sheet.generated_at",
        )

        # 基础财务数据
        section_cell = self._write_cell_value(
            sheet, 4, 1, "一、基础财务数据", source="summary_sheet.section"
        )
        section_cell.font = self.DEFAULT_STYLES["header_font"]

        basic_info = [
            ("营业收入", financial_data.get("sales_revenue", 0)),
            ("工资总额", financial_data.get("total_wages", 0)),
            ("利润总额", financial_data.get("total_profit", 0)),
        ]

        row = 5
        for item_name, item_value in basic_info:
            self._write_cell_value(sheet, row, 1, item_name, source="summary_sheet.basic")
            value_cell = self._write_cell_value(
                sheet,
                row,
                2,
                float(item_value) if item_value else 0,
                source="summary_sheet.basic",
            )
            value_cell.number_format = self.DEFAULT_STYLES["number_format"]
            row += 1

        # 税金合计
        row += 1
        section_cell = self._write_cell_value(
            sheet, row, 1, "二、应缴税金合计", source="summary_sheet.tax_total"
        )
        section_cell.font = self.DEFAULT_STYLES["header_font"]
        value_cell = self._write_cell_value(
            sheet,
            row,
            2,
            float(tax_result.get("total_tax", 0)),
            source="summary_sheet.tax_total",
        )
        value_cell.font = self.DEFAULT_STYLES["header_font"]
        value_cell.number_format = self.DEFAULT_STYLES["number_format"]

        # 纳税调整
        row += 2
        section_cell = self._write_cell_value(
            sheet, row, 1, "三、纳税调整合计", source="summary_sheet.adjustment_total"
        )
        section_cell.font = self.DEFAULT_STYLES["header_font"]
        if "summary" in adjustment_result:
            value_cell = self._write_cell_value(
                sheet,
                row,
                2,
                float(adjustment_result["summary"].get("total_adjustment", 0)),
                source="summary_sheet.adjustment_total",
            )
            value_cell.number_format = self.DEFAULT_STYLES["number_format"]

        # 调整列宽
        sheet.column_dimensions["A"].width = 20
        sheet.column_dimensions["B"].width = 15

    def fill_financial_data(
        self,
        sheet_name: str,
        financial_data: Dict[str, Any],
        start_row: int = 1,
        start_col: int = 1,
    ) -> None:
        """
        填充基础财务数据

        Args:
            sheet_name: 工作表名称
            financial_data: 财务数据字典
            start_row: 起始行
            start_col: 起始列
        """
        if self.workbook is None:
            raise ValueError("请先加载或创建工作簿")

        if sheet_name not in self.workbook.sheetnames:
            self.workbook.create_sheet(sheet_name)

        sheet = self.workbook[sheet_name]

        # 标题
        title_cell = self._write_cell_value(
            sheet, start_row, start_col, "基础财务数据", source="financial_data.title"
        )
        title_cell.font = self.DEFAULT_STYLES["title_font"]
        sheet.merge_cells(
            start_row=start_row,
            start_column=start_col,
            end_row=start_row,
            end_column=start_col + 3,
        )

        current_row = start_row + 2

        # 表头
        headers = ["项目", "金额（元）", "备注", ""]
        self._write_row(sheet, current_row, start_col, headers, is_header=True)
        current_row += 1

        # 数据项
        data_items = [
            (
                "营业收入",
                financial_data.get("revenue", financial_data.get("sales_revenue", 0)),
            ),
            ("工资总额", financial_data.get("total_wages", 0)),
            (
                "利润总额",
                financial_data.get(
                    "accounting_profit", financial_data.get("total_profit", 0)
                ),
            ),
            (
                "业务招待费",
                financial_data.get("entertainment_expense", {}).get("amount", 0)
                if isinstance(financial_data.get("entertainment_expense"), dict)
                else financial_data.get("entertainment_expense", 0),
            ),
            (
                "广告费",
                financial_data.get("advertising_expense", {}).get("amount", 0)
                if isinstance(financial_data.get("advertising_expense"), dict)
                else financial_data.get("advertising_expense", 0),
            ),
            (
                "职工福利费",
                financial_data.get("welfare_expense", {}).get("amount", 0)
                if isinstance(financial_data.get("welfare_expense"), dict)
                else financial_data.get("welfare_expense", 0),
            ),
            (
                "工会经费",
                financial_data.get("union_expense", {}).get("amount", 0)
                if isinstance(financial_data.get("union_expense"), dict)
                else financial_data.get("union_expense", 0),
            ),
            (
                "职工教育经费",
                financial_data.get("education_expense", {}).get("amount", 0)
                if isinstance(financial_data.get("education_expense"), dict)
                else financial_data.get("education_expense", 0),
            ),
            (
                "公益性捐赠",
                financial_data.get("donation_expense", {}).get("amount", 0)
                if isinstance(financial_data.get("donation_expense"), dict)
                else financial_data.get("donation_expense", 0),
            ),
            (
                "研发费用",
                financial_data.get("rd_expense", {}).get("amount", 0)
                if isinstance(financial_data.get("rd_expense"), dict)
                else financial_data.get("rd_expense", 0),
            ),
        ]

        for item_name, item_value in data_items:
            value = float(item_value) if item_value else 0.0
            row_data = [item_name, value, "", ""]
            self._write_row(sheet, current_row, start_col, row_data)
            current_row += 1

    def save(self, output_path: str, overwrite: bool = False) -> str:
        """
        保存工作簿

        Args:
            output_path: 输出文件路径
            overwrite: 是否覆盖已存在的文件

        Returns:
            str: 保存的文件路径
        """
        if self.workbook is None:
            raise ValueError("没有可保存的工作簿")

        path = validate_path(output_path)

        if os.path.exists(path) and not overwrite:
            raise FileExistsError(f"文件已存在: {path}")

        # 确保输出目录存在
        os.makedirs(os.path.dirname(path), exist_ok=True)

        self.workbook.save(path)
        self.output_path = path
        logger.info("工作簿已保存: %s", path)

        return path

    def save_with_timestamp(
        self, output_dir: str, filename_prefix: str = "税务底稿"
    ) -> str:
        """
        带时间戳保存工作簿

        Args:
            output_dir: 输出目录
            filename_prefix: 文件名前缀

        Returns:
            str: 保存的文件路径
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{filename_prefix}_{timestamp}.xlsx"
        output_path = os.path.join(output_dir, filename)

        return self.save(output_path, overwrite=True)

    def fill_from_template(
        self,
        template_path: str,
        output_path: str,
        data_mapping: Dict[str, Any],
        preserve_formulas: bool = True,
    ) -> str:
        """
        从模板文件填充数据（保留公式和格式）

        Args:
            template_path: 模板文件路径
            output_path: 输出文件路径
            data_mapping: 数据映射字典 {工作表名：{单元格地址：值}}
            preserve_formulas: 是否保留公式单元格（默认 True）

        Returns:
            str: 输出文件路径
        """
        import shutil

        # 1. 复制模板文件
        shutil.copy2(template_path, output_path)

        # 2. 加载复制后的文件
        self.workbook = load_workbook(output_path)
        logger.info("从模板加载：%s", template_path)

        # 3. 填充数据
        for sheet_name, cells_data in data_mapping.items():
            if sheet_name not in self.workbook.sheetnames:
                logger.warning("工作表不存在：%s", sheet_name)
                continue

            sheet = self.workbook[sheet_name]

            for cell_address, value in cells_data.items():
                cell = sheet[cell_address]

                # 如果保留公式且单元格已有公式，跳过
                if preserve_formulas and cell.value:
                    if isinstance(cell.value, str) and cell.value.startswith("="):
                        logger.debug("保留公式单元格：%s!%s", sheet_name, cell_address)
                        continue

                # 填充数据
                if value is not None:
                    if isinstance(value, (int, float)):
                        cell.value = float(value)
                    else:
                        cell.value = str(value)
                    logger.debug("填充数据：%s!%s = %s", sheet_name, cell_address, value)

        # 4. 保存
        self.workbook.save(output_path)
        self.workbook.close()

        logger.info("已保存到：%s", output_path)
        return output_path

    def sumifs(
        self, sum_range: list, criteria_range: list, criteria_value: any
    ) -> float:
        """
        Excel SUMIFS 函数的 Python 实现

        Args:
            sum_range: 求和范围
            criteria_range: 条件范围
            criteria_value: 条件值

        Returns:
            float: 求和结果
        """
        from decimal import Decimal

        total = Decimal("0.00")
        for i, criteria in enumerate(criteria_range):
            if criteria == criteria_value:
                try:
                    if i < len(sum_range) and sum_range[i] is not None:
                        total += Decimal(str(sum_range[i]))
                except (ValueError, TypeError):
                    continue

        return float(total)

    def close(self) -> None:
        """
        关闭工作簿
        """
        if self.workbook:
            self.workbook.close()
            self.workbook = None
            logger.info("工作簿已关闭")

    def __enter__(self):
        """上下文管理器入口"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.close()
        return False


# 别名，保持向后兼容
WorksheetFiller = FillWorksheet
