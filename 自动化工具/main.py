#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
税金底稿自动填报系统 - 主程序入口

仅负责 CLI 交互入口。核心逻辑已拆分至:
- workflow.py: 业务编排
- serializers.py: 数据转换与序列化
- constants.py: 常量定义
- tax_core/: 共享核心计算包
"""

import logging
import os
import sys
from pathlib import Path

_current_dir = os.path.dirname(os.path.abspath(__file__))
_repo_root = os.path.dirname(_current_dir)
sys.path.insert(0, _current_dir)
if _repo_root not in sys.path:
    sys.path.insert(0, _repo_root)

from workflow import (
    run_tax_workflow,
    validate_file_path,
    ensure_default_template,
    calculate_taxes,
    calculate_adjustments,
    load_financial_data,
    fill_tax_worksheet,
    generate_adjustment_report,
)
from constants import ADJUSTMENT_KEY_MAPPING, TAX_OVERRIDE_PATHS, REGION_LOCATION_MAPPING
from serializers import summarize_tax_results


def setup_logging(log_file=None):
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    if log_file:
        logging.basicConfig(
            level=logging.INFO,
            format=log_format,
            handlers=[
                logging.FileHandler(log_file, encoding="utf-8"),
                logging.StreamHandler(),
            ],
        )
    else:
        logging.basicConfig(
            level=logging.INFO,
            format=log_format,
            handlers=[logging.StreamHandler()],
        )
    return logging.getLogger(__name__)


def main():
    cli_logger = setup_logging()
    cli_logger.info("=" * 60)
    cli_logger.info("税金底稿自动填报系统启动")
    cli_logger.info("=" * 60)
    try:
        print("\n" + "=" * 60)
        print("税金底稿自动填报系统")
        print("=" * 60)
        data_file = input("\n请输入财务数据Excel文件路径: ").strip()
        template_file = input("请输入税务底稿模板文件路径（直接回车使用默认模板）: ").strip()
        result = run_tax_workflow(
            data_file=data_file,
            template_file=template_file or None,
            workflow_logger=cli_logger,
        )
        print("\n" + "=" * 60)
        print("处理完成！")
        print("=" * 60)
        print(f"\n生成的文件:")
        print(f"  1. 税务底稿: {result['output_excel']}")
        print(f"  2. 调整报告: {result['output_report']}")
        print("\n请查看输出文件以确认结果。")
        print("=" * 60)
        cli_logger.info("税金底稿自动填报系统执行完成")
    except FileNotFoundError as exc:
        cli_logger.error("文件未找到: %s", exc)
        print(f"\n错误: {exc}")
        return 1
    except ValueError as exc:
        cli_logger.error("参数错误: %s", exc)
        print(f"\n错误: {exc}")
        return 1
    except Exception as exc:
        cli_logger.exception("执行过程中发生错误: %s", exc)
        print(f"\n错误: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
