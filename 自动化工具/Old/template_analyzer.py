#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Excel 模板分析器 - 提取所有工作表的公式和结构
"""

import sys
import json
from pathlib import Path
from openpyxl import load_workbook


def main():
    # 模板文件路径 (使用绝对路径避免编码问题)
    template_dir = Path(r"税金底稿自动填报\文档")
    template_file = template_dir / "2026.03.04 税金底稿 - 示例征期 2026.2 月.xlsx"

    print("=" * 80)
    print("Excel 模板分析器")
    print("=" * 80)
    print(f"\n分析文件：{template_file.name}")
    print(f"完整路径：{template_file.absolute()}")

    # 检查文件是否存在
    if not template_file.exists():
        print(f"错误：文件不存在 - {template_file}")
        sys.exit(1)

    print(f"文件大小：{template_file.stat().st_size:,} 字节")

    # 加载工作簿
    try:
        wb = load_workbook(template_file, read_only=True, data_only=False)
        print(f"\n✓ 成功加载工作簿!")
    except Exception as e:
        print(f"✗ 错误：无法加载文件 - {e}")
        sys.exit(1)

    # 初始化报告
    report = {
        "file_info": {
            "name": template_file.name,
            "size_bytes": template_file.stat().st_size,
            "sheet_count": len(wb.sheetnames),
            "sheet_names": wb.sheetnames,
        },
        "sheets": [],
        "all_formulas": [],
        "cross_sheet_references": [],
        "data_labels": [],
    }

    # 分析每个工作表
    print(f"\n工作表数量：{len(wb.sheetnames)}")
    print("=" * 80)

    for idx, sheet_name in enumerate(wb.sheetnames, 1):
        sheet = wb[sheet_name]

        print(f"\n工作表 {idx:2d}/{len(wb.sheetnames)}: {sheet_name}")
        print(f"  维度：{sheet.dimensions}")
        print(f"  行数：{sheet.max_row:5d}, 列数：{sheet.max_column:2d}")

        sheet_info = {
            "index": idx,
            "name": sheet_name,
            "dimensions": sheet.dimensions,
            "max_row": sheet.max_row,
            "max_column": sheet.max_column,
            "formula_count": 0,
            "formulas": [],
            "category": categorize_sheet(sheet_name),
        }

        # 分析前 100 行查找公式
        formulas_found = []
        labels_found = []

        for row_idx in range(1, min(101, sheet.max_row + 1)):
            for col_idx in range(1, min(30, sheet.max_column + 1)):
                cell = sheet.cell(row=row_idx, column=col_idx)
                if cell.value:
                    if isinstance(cell.value, str) and cell.value.startswith("="):
                        # 找到公式
                        formula_info = {
                            "sheet": sheet_name,
                            "cell": cell.coordinate,
                            "row": row_idx,
                            "col": col_idx,
                            "formula": cell.value,
                        }
                        formulas_found.append(formula_info)
                        sheet_info["formula_count"] += 1

                        # 检查跨表引用
                        if "!" in cell.value:
                            report["cross_sheet_references"].append(formula_info)
                    elif row_idx <= 20 and not isinstance(cell.value, str):
                        # 记录标签（前 20 行非公式内容）
                        labels_found.append(
                            {
                                "sheet": sheet_name,
                                "cell": cell.coordinate,
                                "row": row_idx,
                                "col": col_idx,
                                "label": str(cell.value)[:100],
                            }
                        )

        sheet_info["formulas"] = formulas_found
        sheet_info["labels"] = labels_found[:50]  # 只保留前 50 个标签
        report["sheets"].append(sheet_info)
        report["all_formulas"].extend(formulas_found)
        report["data_labels"].extend(labels_found[:20])

        print(f"  ✓ 公式数量：{sheet_info['formula_count']}")
        print(f"  ✓ 类别：{sheet_info['category']}")

        # 显示前 3 个公式
        if formulas_found:
            print(f"  前 3 个公式:")
            for f in formulas_found[:3]:
                formula_display = (
                    f["formula"][:60] + "..."
                    if len(f["formula"]) > 60
                    else f["formula"]
                )
                print(f"    {f['cell']}: {formula_display}")

    # 保存报告
    output_file = template_dir / "template_analysis_report.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2, default=str)

    # 打印摘要
    print(f"\n{'=' * 80}")
    print("分析摘要")
    print("=" * 80)

    # 按类别统计
    categories = {}
    for sheet in report["sheets"]:
        cat = sheet["category"]
        if cat not in categories:
            categories[cat] = {"count": 0, "names": []}
        categories[cat]["count"] += 1
        categories[cat]["names"].append(sheet["name"])

    print(f"\n工作表分类:")
    for cat, info in categories.items():
        print(f"  {cat}: {info['count']} 个")
        for name in info["names"][:3]:
            print(f"    - {name}")
        if len(info["names"]) > 3:
            print(f"    ... 还有 {info['count'] - 3} 个")

    print(f"\n总公式数：{len(report['all_formulas'])}")
    print(f"跨表引用数：{len(report['cross_sheet_references'])}")
    print(f"数据标签数：{len(report['data_labels'])}")
    print(f"\n✓ 报告已保存：{output_file}")
    print("=" * 80)

    return report


def categorize_sheet(sheet_name):
    """根据工作表名称分类"""
    if "税金底稿" in sheet_name or "税金申报" in sheet_name:
        return "main_tax"  # 主要税金表
    elif "示例" in sheet_name and "表" in sheet_name:
        return "finance"  # 财务数据表
    elif "专票" in sheet_name or "普票" in sheet_name or "认证" in sheet_name:
        return "invoice"  # 发票认证表
    elif "凭证" in sheet_name:
        return "voucher"  # 凭证汇总表
    elif "印花税" in sheet_name or "统计" in sheet_name:
        return "config"  # 配置表
    elif "台账" in sheet_name or "计划" in sheet_name:
        return "auxiliary"  # 辅助表格
    elif "FB" in sheet_name:
        return "balance"  # 资产负债表
    elif "映像" in sheet_name:
        return "image"  # 映像表
    else:
        return "other"  # 其他


if __name__ == "__main__":
    main()
