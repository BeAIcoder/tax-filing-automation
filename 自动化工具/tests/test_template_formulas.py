#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模板公式验证测试
基于实际模板公式的单元测试
"""

import pytest
import sys
import os
from decimal import Decimal
from pathlib import Path

# conftest.py 已经设置了路径和导入了模块
from core.tax_calculator import TaxCalculator
from core.tax_adjustment import TaxAdjustment
from core.config_manager import ConfigManager


class TestTemplateFormulas:
    """基于模板公式的测试类"""

    @pytest.fixture
    def config_path(self):
        """配置文件路径"""
        return str(Path(__file__).parent.parent / "config" / "tax_config.json")

    @pytest.fixture
    def tax_calculator(self, config_path):
        """税金计算器"""
        return TaxCalculator(config_path)

    @pytest.fixture
    def tax_adjustment(self, config_path):
        """税务调整计算器"""
        return TaxAdjustment(config_path)

    # ========== 增值税计算测试 ==========

    def test_vat_calculation_from_template(self, tax_calculator):
        """
        测试增值税计算（基于模板税金计提底稿数据）

        模板公式:
        D3 = SUMIFS(映像!F:F, 映像!$A:$A, 税金计提底稿!$A3)
        E3 = SUMIFS(映像!G:G, 映像!$A:$A, 税金计提底稿!$A3)

        假设从映像表汇总的数据:
        - 销售额：1,130,000 元 (含税)
        - 采购额：678,000 元 (含税)
        - 税率：13%
        """
        result = tax_calculator.calculate_vat(
            sales_amount=1130000,
            purchases_amount=678000,
            vat_rate=0.13,
            is_tax_included=True,
        )

        # 销项税额：1130000 / 1.13 * 0.13 = 130000
        assert result["销项税额"] == Decimal("130000.00")

        # 进项税额：678000 / 1.13 * 0.13 = 78000
        assert result["进项税额"] == Decimal("78000.00")

        # 应纳增值税：130000 - 78000 = 52000
        assert result["应纳增值税额"] == Decimal("52000.00")

    def test_vat_with_carry_forward(self, tax_calculator):
        """
        测试增值税留抵税额

        模板场景：进项大于销项
        """
        result = tax_calculator.calculate_vat(
            sales_amount=500000,
            purchases_amount=1000000,
            vat_rate=0.13,
            is_tax_included=True,
        )

        # 应纳增值税应为 0
        assert result["应纳增值税额"] == Decimal("0.00")

        # 产生留抵税额
        assert result["留抵税额"] > 0

    # ========== 附加税计算测试 ==========

    def test_surcharge_calculation_from_template(self, tax_calculator):
        """
        测试附加税计算（基于模板公式）

        模板公式:
        B6 = C23 (城建税)
        F6 = F23 (教育费附加)
        G6 = G23 (地方教育附加)

        假设应纳增值税：52,000 元
        """
        result = tax_calculator.calculate_surcharges(
            vat_payable=52000, location_type="city"
        )

        # 城建税：52000 * 7% = 3640
        assert result["城市维护建设税"] == Decimal("3640.00")

        # 教育费附加：52000 * 3% = 1560
        assert result["教育费附加"] == Decimal("1560.00")

        # 地方教育附加：52000 * 2% = 1040
        assert result["地方教育附加"] == Decimal("1040.00")

        # 合计：6240
        assert result["附加税合计"] == Decimal("6240.00")

    def test_surcharge_county_location(self, tax_calculator):
        """测试县镇地区附加税"""
        result = tax_calculator.calculate_surcharges(
            vat_payable=52000, location_type="county"
        )

        # 城建税：52000 * 5% = 2600
        assert result["城市维护建设税"] == Decimal("2600.00")

    # ========== 企业所得税计算测试 ==========

    def test_income_tax_standard(self, tax_calculator):
        """
        测试企业所得税（一般企业）

        模板公式：E4 = 认证进项汇总表 02 月已填!M20

        假设:
        - 收入总额：10,000,000 元
        - 扣除总额：8,000,000 元
        - 税率：25%
        """
        result = tax_calculator.calculate_income_tax(
            total_income=10000000, total_deductions=8000000
        )

        # 应纳税所得额：2,000,000
        assert result["应纳税所得额"] == Decimal("2000000.00")

        # 应纳税额：2000000 * 25% = 500000
        assert result["应纳税额"] == Decimal("500000.00")

    def test_income_tax_small_micro_tier1(self, tax_calculator):
        """
        测试小微企业所得税（第一档）

        模板场景：应纳税所得额 ≤ 100 万

        政策：2023年第12号公告，减按25%计入应纳税所得额，税率20%
        实际税负：5%
        """
        result = tax_calculator.calculate_income_tax(
            total_income=1200000, total_deductions=200000, is_small_micro=True
        )

        # 应纳税所得额：1,000,000
        assert result["应纳税所得额"] == Decimal("1000000.00")

        # 应纳税额：1000000 * 5% = 50000
        assert result["应纳税额"] == Decimal("50000.00")

    def test_income_tax_small_micro_tier2(self, tax_calculator):
        """
        测试小微企业所得税（第二档）

        模板场景：100 万 < 应纳税所得额 ≤ 300 万

        政策：2023年第12号公告，统一按25%计入应纳税所得额，税率20%
        实际税负：5%
        """
        result = tax_calculator.calculate_income_tax(
            total_income=3200000, total_deductions=200000, is_small_micro=True
        )

        # 应纳税所得额：3,000,000
        assert result["应纳税所得额"] == Decimal("3000000.00")

        # 统一计算: 300万 * 5% = 150000
        assert result["应纳税额"] == Decimal("150000.00")

    # ========== 纳税调整测试 ==========

    def test_entertainment_expense_adjustment(self, tax_adjustment):
        """
        测试业务招待费纳税调整

        模板逻辑：
        扣除限额 = MIN(实际发生额×60%, 营业收入×5‰)

        假设:
        - 业务招待费：100,000 元
        - 营业收入：10,000,000 元
        """
        result = tax_adjustment.calculate_entertainment_expense_adjustment(
            actual_expense=100000, sales_revenue=10000000
        )

        # 60% 限额：100000 * 60% = 60000
        assert result["limit_by_percentage"] == Decimal("60000.00")

        # 5‰限额：10000000 * 5‰ = 50000
        assert result["limit_by_revenue"] == Decimal("50000.00")

        # 扣除限额：MIN(60000, 50000) = 50000
        assert result["deduction_limit"] == Decimal("50000.00")

        # 调整额：50000 - 100000 = -50000 (调增)
        assert result["adjustment"] == Decimal("-50000.00")
        assert result["adjustment_type"] == "调增"

    def test_advertising_expense_adjustment(self, tax_adjustment):
        """
        测试广告费纳税调整

        模板逻辑：
        扣除限额 = 营业收入 × 15%
        超过部分可结转以后年度

        假设:
        - 广告费：2,000,000 元
        - 营业收入：10,000,000 元
        """
        result = tax_adjustment.calculate_advertising_expense_adjustment(
            actual_expense=2000000, sales_revenue=10000000
        )

        # 扣除限额：10000000 * 15% = 1500000
        assert result["deduction_limit"] == Decimal("1500000.00")

        # 调整额：1500000 - 2000000 = -500000 (调增)
        assert result["adjustment"] == Decimal("-500000.00")

        # 结转以后年度：0 (因为当年已用完限额)
        assert result["new_carry_forward"] == Decimal("0.00")

    def test_welfare_expense_adjustment(self, tax_adjustment):
        """
        测试职工福利费纳税调整

        模板逻辑：
        扣除限额 = 工资总额 × 14%

        假设:
        - 福利费：300,000 元
        - 工资总额：2,000,000 元
        """
        result = tax_adjustment.calculate_welfare_expense_adjustment(
            actual_expense=300000, total_wages=2000000
        )

        # 扣除限额：2000000 * 14% = 280000
        assert result["deduction_limit"] == Decimal("280000.00")

        # 调整额：280000 - 300000 = -20000 (调增)
        assert result["adjustment"] == Decimal("-20000.00")

    def test_union_expense_adjustment(self, tax_adjustment):
        """测试工会经费调整"""
        result = tax_adjustment.calculate_union_expense_adjustment(
            actual_expense=50000, total_wages=2000000
        )

        # 扣除限额：2000000 * 2% = 40000
        assert result["deduction_limit"] == Decimal("40000.00")

        # 调整额：40000 - 50000 = -10000 (调增)
        assert result["adjustment"] == Decimal("-10000.00")

    def test_education_expense_adjustment(self, tax_adjustment):
        """测试职工教育经费调整"""
        result = tax_adjustment.calculate_education_expense_adjustment(
            actual_expense=200000, total_wages=2000000
        )

        # 扣除限额：2000000 * 8% = 160000
        assert result["deduction_limit"] == Decimal("160000.00")

        # 调整额：160000 - 200000 = -40000 (调增)
        assert result["adjustment"] == Decimal("-40000.00")

    def test_rd_deduction(self, tax_adjustment):
        """
        测试研发费用加计扣除

        模板逻辑：
        加计扣除额 = 实际发生额 × 100%

        假设:
        - 研发费用：500,000 元
        """
        result = tax_adjustment.calculate_rd_deduction(actual_rd_expense=500000)

        # 加计扣除额：500000 * 100% = 500000
        assert result["additional_deduction"] == Decimal("500000.00")

    # ========== 综合计算测试 ==========

    def test_all_adjustments_summary(self, tax_adjustment):
        """
        测试所有纳税调整综合计算
        """
        financial_data = {
            "sales_revenue": 10000000,
            "total_wages": 2000000,
            "total_profit": 2000000,
            "entertainment_expense": 100000,
            "advertising_expense": 2000000,
            "welfare_expense": 300000,
            "union_expense": 50000,
            "education_expense": 200000,
            "donation_expense": 150000,
            "rd_expense": 500000,
        }

        result = tax_adjustment.calculate_all_adjustments(financial_data)

        # 验证汇总数据
        assert "summary" in result
        assert "total_adjustment" in result["summary"]
        assert "adjustment_details" in result["summary"]

        # 验证各调整项
        assert "entertainment_expense" in result
        assert "advertising_expense" in result
        assert "welfare_expense" in result
        assert "union_expense" in result
        assert "education_expense" in result
        assert "donation_expense" in result
        assert "rd_deduction" in result


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
