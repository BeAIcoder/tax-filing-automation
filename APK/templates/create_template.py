#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
创建税务底稿Excel模板
"""

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter


def create_tax_worksheet_template(output_path=None):
    """创建税务底稿Excel模板"""
    wb = Workbook()
    
    # 定义样式
    header_font = Font(name='微软雅黑', size=12, bold=True, color='FFFFFF')
    header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
    title_font = Font(name='微软雅黑', size=14, bold=True)
    data_font = Font(name='微软雅黑', size=11)
    number_font = Font(name='Arial', size=11)
    
    center_align = Alignment(horizontal='center', vertical='center', wrap_text=True)
    left_align = Alignment(horizontal='left', vertical='center', wrap_text=True)
    right_align = Alignment(horizontal='right', vertical='center')
    
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # ========== Sheet 1: 增值税计算表 ==========
    ws1 = wb.active
    ws1.title = '增值税计算表'
    
    # 标题
    ws1.merge_cells('A1:F1')
    ws1['A1'] = '增值税计算表'
    ws1['A1'].font = title_font
    ws1['A1'].alignment = center_align
    
    # 表头
    headers1 = ['项目', '金额（元）', '税率', '税额（元）', '备注', '序号']
    for col, header in enumerate(headers1, start=1):
        cell = ws1.cell(row=3, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = thin_border
    
    # 数据行
    vat_items = [
        ('一、销项税额', '', '', '', '', ''),
        ('销售货物', '', '', '', '', 1),
        ('提供劳务', '', '', '', '', 2),
        ('销项税额合计', '', '', '', '', ''),
        ('', '', '', '', '', ''),
        ('二、进项税额', '', '', '', '', ''),
        ('购买货物', '', '', '', '', 3),
        ('接受劳务', '', '', '', '', 4),
        ('进项税额合计', '', '', '', '', ''),
        ('', '', '', '', '', ''),
        ('三、应纳增值税额', '', '', '', '', ''),
    ]
    
    for row_idx, item in enumerate(vat_items, start=4):
        for col_idx, value in enumerate(item, start=1):
            cell = ws1.cell(row=row_idx, column=col_idx, value=value)
            cell.font = data_font if col_idx <= 2 else number_font
            cell.alignment = left_align if col_idx == 1 else right_align
            cell.border = thin_border
    
    # 设置列宽
    ws1.column_dimensions['A'].width = 20
    ws1.column_dimensions['B'].width = 15
    ws1.column_dimensions['C'].width = 10
    ws1.column_dimensions['D'].width = 15
    ws1.column_dimensions['E'].width = 20
    ws1.column_dimensions['F'].width = 8
    
    # ========== Sheet 2: 企业所得税计算表 ==========
    ws2 = wb.create_sheet('企业所得税计算表')
    
    ws2.merge_cells('A1:D1')
    ws2['A1'] = '企业所得税计算表'
    ws2['A1'].font = title_font
    ws2['A1'].alignment = center_align
    
    headers2 = ['项目', '金额（元）', '备注', '序号']
    for col, header in enumerate(headers2, start=1):
        cell = ws2.cell(row=3, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = thin_border
    
    income_tax_items = [
        ('一、收入总额', '', '', ''),
        ('主营业务收入', '', '', 1),
        ('其他业务收入', '', '', 2),
        ('投资收益', '', '', 3),
        ('营业外收入', '', '', 4),
        ('收入合计', '', '', ''),
        ('', '', '', ''),
        ('二、扣除项目', '', '', ''),
        ('主营业务成本', '', '', 5),
        ('税金及附加', '', '', 6),
        ('销售费用', '', '', 7),
        ('管理费用', '', '', 8),
        ('财务费用', '', '', 9),
        ('扣除合计', '', '', ''),
        ('', '', '', ''),
        ('三、纳税调整', '', '', ''),
        ('纳税调整增加额', '', '', ''),
        ('纳税调整减少额', '', '', ''),
        ('调整后应纳税所得额', '', '', ''),
        ('', '', '', ''),
        ('四、应纳税额计算', '', '', ''),
        ('适用税率', '', '', ''),
        ('应纳税额', '', '', ''),
        ('减免税额', '', '', ''),
        ('实际应纳税额', '', '', ''),
    ]
    
    for row_idx, item in enumerate(income_tax_items, start=4):
        for col_idx, value in enumerate(item, start=1):
            cell = ws2.cell(row=row_idx, column=col_idx, value=value)
            cell.font = data_font
            cell.alignment = left_align if col_idx == 1 else right_align
            cell.border = thin_border
    
    ws2.column_dimensions['A'].width = 25
    ws2.column_dimensions['B'].width = 18
    ws2.column_dimensions['C'].width = 25
    ws2.column_dimensions['D'].width = 8
    
    # ========== Sheet 3: 附加税计算表 ==========
    ws3 = wb.create_sheet('附加税计算表')
    
    ws3.merge_cells('A1:D1')
    ws3['A1'] = '附加税计算表'
    ws3['A1'].font = title_font
    ws3['A1'].alignment = center_align
    
    headers3 = ['税种', '计税依据（元）', '税率', '应纳税额（元）']
    for col, header in enumerate(headers3, start=1):
        cell = ws3.cell(row=3, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = thin_border
    
    surcharge_items = [
        ('城市维护建设税', '', '', ''),
        ('教育费附加', '', '', ''),
        ('地方教育附加', '', '', ''),
        ('附加税合计', '', '', ''),
    ]
    
    for row_idx, item in enumerate(surcharge_items, start=4):
        for col_idx, value in enumerate(item, start=1):
            cell = ws3.cell(row=row_idx, column=col_idx, value=value)
            cell.font = data_font
            cell.alignment = center_align if col_idx == 1 else right_align
            cell.border = thin_border
    
    ws3.column_dimensions['A'].width = 20
    ws3.column_dimensions['B'].width = 18
    ws3.column_dimensions['C'].width = 10
    ws3.column_dimensions['D'].width = 18
    
    # ========== Sheet 4: 纳税调整明细表 ==========
    ws4 = wb.create_sheet('纳税调整明细表')
    
    ws4.merge_cells('A1:F1')
    ws4['A1'] = '纳税调整明细表'
    ws4['A1'].font = title_font
    ws4['A1'].alignment = center_align
    
    headers4 = ['调整项目', '账载金额（元）', '税收金额（元）', '调增金额（元）', '调减金额（元）', '备注']
    for col, header in enumerate(headers4, start=1):
        cell = ws4.cell(row=3, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = thin_border
    
    adjustment_items = [
        ('业务招待费', '', '', '', '', ''),
        ('广告费和业务宣传费', '', '', '', '', ''),
        ('职工福利费', '', '', '', '', ''),
        ('工会经费', '', '', '', '', ''),
        ('职工教育经费', '', '', '', '', ''),
        ('捐赠支出', '', '', '', '', ''),
        ('研发费用加计扣除', '', '', '', '', ''),
        ('其他调整项目', '', '', '', '', ''),
        ('调整合计', '', '', '', '', ''),
    ]
    
    for row_idx, item in enumerate(adjustment_items, start=4):
        for col_idx, value in enumerate(item, start=1):
            cell = ws4.cell(row=row_idx, column=col_idx, value=value)
            cell.font = data_font
            cell.alignment = left_align if col_idx == 1 else right_align
            cell.border = thin_border
    
    ws4.column_dimensions['A'].width = 22
    ws4.column_dimensions['B'].width = 16
    ws4.column_dimensions['C'].width = 16
    ws4.column_dimensions['D'].width = 16
    ws4.column_dimensions['E'].width = 16
    ws4.column_dimensions['F'].width = 20
    
    # ========== Sheet 5: 基础数据表 ==========
    ws5 = wb.create_sheet('基础数据')
    
    ws5.merge_cells('A1:C1')
    ws5['A1'] = '基础财务数据'
    ws5['A1'].font = title_font
    ws5['A1'].alignment = center_align
    
    headers5 = ['数据项', '金额（元）', '备注']
    for col, header in enumerate(headers5, start=1):
        cell = ws5.cell(row=3, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_align
        cell.border = thin_border
    
    basic_items = [
        ('营业收入', '', ''),
        ('营业成本', '', ''),
        ('利润总额', '', ''),
        ('工资总额', '', ''),
        ('业务招待费', '', ''),
        ('广告费', '', ''),
        ('职工福利费', '', ''),
        ('工会经费', '', ''),
        ('职工教育经费', '', ''),
        ('捐赠支出', '', ''),
        ('研发费用', '', ''),
        ('增值税进项', '', ''),
        ('增值税销项', '', ''),
    ]
    
    for row_idx, item in enumerate(basic_items, start=4):
        for col_idx, value in enumerate(item, start=1):
            cell = ws5.cell(row=row_idx, column=col_idx, value=value)
            cell.font = data_font
            cell.alignment = left_align if col_idx == 1 else right_align
            cell.border = thin_border
    
    ws5.column_dimensions['A'].width = 20
    ws5.column_dimensions['B'].width = 18
    ws5.column_dimensions['C'].width = 25
    
    # 保存模板
    if output_path is None:
        output_path = Path.cwd() / "底稿模板.xlsx"
    else:
        output_path = Path(output_path)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    print(f"模板已创建: {output_path}")
    return str(output_path)


if __name__ == '__main__':
    create_tax_worksheet_template()
