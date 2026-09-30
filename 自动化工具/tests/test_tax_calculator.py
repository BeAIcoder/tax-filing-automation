#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
税金计算器单元测试
测试 TaxCalculator 类的所有方法
"""

import pytest
import sys
import os
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.tax_calculator import TaxCalculator
from core.config_manager import ConfigManager
from core.exceptions import ValidationError


class TestTaxCalculator:
    """税金计算器测试类"""
    
    @pytest.fixture
    def config_manager(self):
        """配置管理器fixture"""
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), 
            'config', 
            'tax_config.json'
        )
        return ConfigManager(config_path)
    
    @pytest.fixture
    def tax_calculator(self, config_manager):
        """税金计算器 fixture"""
        return TaxCalculator(config_manager=config_manager)
    
    # ========== 增值税计算测试 ==========
    
    def test_vat_calculation_basic(self, tax_calculator):
        """测试增值税基本计算（含税模式）"""
        # 含税销售额 1,130,000，含税采购额 678,000
        result = tax_calculator.calculate_vat(
            sales_amount=1130000,
            purchases_amount=678000,
            vat_rate=0.13,
            is_tax_included=True
        )
        
        assert '销项税额' in result
        assert '进项税额' in result
        assert '应纳增值税额' in result
        
        # 销项税额: 1130000 / 1.13 * 0.13 = 130000
        assert result['销项税额'] == pytest.approx(130000, rel=1e-2)
        # 进项税额: 678000 / 1.13 * 0.13 = 78000
        assert result['进项税额'] == pytest.approx(78000, rel=1e-2)
        # 应纳增值税额: 130000 - 78000 = 52000
        assert result['应纳增值税额'] == pytest.approx(52000, rel=1e-2)
    
    def test_vat_calculation_excluded_tax(self, tax_calculator):
        """测试不含税金额计算"""
        # 不含税销售额 1,000,000，不含税采购额 600,000
        result = tax_calculator.calculate_vat(
            sales_amount=1000000,
            purchases_amount=600000,
            vat_rate=0.13,
            is_tax_included=False
        )
        
        # 销项税额: 1000000 * 0.13 = 130000
        assert result['销项税额'] == pytest.approx(130000, rel=1e-2)
        # 进项税额: 600000 * 0.13 = 78000
        assert result['进项税额'] == pytest.approx(78000, rel=1e-2)
        # 应纳增值税额: 130000 - 78000 = 52000
        assert result['应纳增值税额'] == pytest.approx(52000, rel=1e-2)
    
    def test_vat_calculation_zero(self, tax_calculator):
        """测试零税额计算"""
        result = tax_calculator.calculate_vat(
            sales_amount=0,
            purchases_amount=0,
            vat_rate=0.13
        )
        
        assert result['销项税额'] == 0
        assert result['进项税额'] == 0
        assert result['应纳增值税额'] == 0
        assert result['留抵税额'] == 0
    
    def test_vat_calculation_with_negative_result(self, tax_calculator):
        """测试进项大于销项的情况（留抵）"""
        result = tax_calculator.calculate_vat(
            sales_amount=500000,
            purchases_amount=1000000,
            vat_rate=0.13,
            is_tax_included=True
        )
        
        # 应纳增值税额应为0，产生留抵
        assert result['应纳增值税额'] == 0
        assert result['留抵税额'] > 0
    
    def test_vat_calculation_invalid_rate(self, tax_calculator):
        """测试无效税率"""
        with pytest.raises(ValidationError):
            tax_calculator.calculate_vat(
                sales_amount=1000000,
                purchases_amount=600000,
                vat_rate=1.5  # 税率 > 1
            )
    
    def test_vat_calculation_negative_amount(self, tax_calculator):
        """测试负金额处理"""
        with pytest.raises(ValidationError):
            tax_calculator.calculate_vat(
                sales_amount=-100000,
                purchases_amount=50000,
                vat_rate=0.13
            )
    
    # ========== 附加税计算测试 ==========
    
    def test_surcharge_calculation_city(self, tax_calculator):
        """测试附加税计算（市区）"""
        result = tax_calculator.calculate_surcharges(
            vat_payable=100000,
            location_type='city'
        )
        
        assert '城市维护建设税' in result
        assert '教育费附加' in result
        assert '地方教育附加' in result
        assert '附加税合计' in result
        
        # 城建税: 100000 * 7% = 7000
        assert result['城市维护建设税'] == pytest.approx(7000, rel=1e-2)
        # 教育费附加: 100000 * 3% = 3000
        assert result['教育费附加'] == pytest.approx(3000, rel=1e-2)
        # 地方教育附加: 100000 * 2% = 2000
        assert result['地方教育附加'] == pytest.approx(2000, rel=1e-2)
        # 合计: 12000
        assert result['附加税合计'] == pytest.approx(12000, rel=1e-2)
    
    def test_surcharge_calculation_county(self, tax_calculator):
        """测试附加税计算（县镇）"""
        result = tax_calculator.calculate_surcharges(
            vat_payable=100000,
            location_type='county'
        )
        
        # 城建税: 100000 * 5% = 5000
        assert result['城市维护建设税'] == pytest.approx(5000, rel=1e-2)
    
    def test_surcharge_calculation_zero(self, tax_calculator):
        """测试零附加税计算"""
        result = tax_calculator.calculate_surcharges(vat_payable=0)
        
        assert result['城市维护建设税'] == 0
        assert result['教育费附加'] == 0
        assert result['地方教育附加'] == 0
        assert result['附加税合计'] == 0
    
    def test_surcharge_negative_vat(self, tax_calculator):
        """测试负增值税（应按0计算附加税）"""
        result = tax_calculator.calculate_surcharges(vat_payable=-10000)
        
        # 负增值税应按0计算
        assert result['附加税合计'] == 0
    
    # ========== 企业所得税计算测试 ==========
    
    def test_income_tax_calculation_basic(self, tax_calculator):
        """测试企业所得税基本计算"""
        result = tax_calculator.calculate_income_tax(
            total_income=10000000,
            total_deductions=8000000
        )
        
        assert '应纳税所得额' in result
        assert '适用税率' in result
        assert '应纳税额' in result
        
        # 应纳税所得额: 10000000 - 8000000 = 2000000
        assert result['应纳税所得额'] == pytest.approx(2000000, rel=1e-2)
        # 25%税率
        assert result['适用税率'] == pytest.approx(0.25, rel=1e-2)
        # 应纳税额: 2000000 * 25% = 500000
        assert result['应纳税额'] == pytest.approx(500000, rel=1e-2)
    
    def test_income_tax_small_micro_tier1(self, tax_calculator):
        """测试小微企业税收优惠（第一档：≤100万）"""
        result = tax_calculator.calculate_income_tax(
            total_income=1200000,
            total_deductions=200000,
            is_small_micro=True
        )
        
        # 应纳税所得额 100 万，实际税率 2.5%
        assert result['应纳税所得额'] == pytest.approx(1000000, rel=1e-2)
        # 2023年第12号公告：小微企业统一按25%计入应纳税所得额，按20%税率缴纳，实际税负5%
        assert result['应纳税额'] == pytest.approx(50000, rel=1e-2)
        assert float(result['实际税负']) == pytest.approx(0.05, rel=1e-2)
    
    def test_income_tax_small_micro_tier2(self, tax_calculator):
        """测试小微企业税收优惠（第二档：100万-300万）"""
        result = tax_calculator.calculate_income_tax(
            total_income=3200000,
            total_deductions=200000,
            is_small_micro=True
        )
        
        # 应纳税所得额300万
        assert result['应纳税所得额'] == pytest.approx(3000000, rel=1e-2)
        # 2023年第12号公告：小微企业统一按25%计入应纳税所得额，按20%税率缴纳，实际税负5%
        # 300万 * 5% = 150000
        assert result['应纳税额'] == pytest.approx(150000, rel=1e-2)
    
    def test_income_tax_small_micro_over_limit(self, tax_calculator):
        """测试小微企业超过300万（按一般企业计算）"""
        result = tax_calculator.calculate_income_tax(
            total_income=5000000,
            total_deductions=1000000,
            is_small_micro=True
        )
        
        # 应纳税所得额400万，超过小微标准，按25%
        assert result['应纳税所得额'] == pytest.approx(4000000, rel=1e-2)
        # 超过300万不再享受小微优惠
        assert result['应纳税额'] == pytest.approx(1000000, rel=1e-2)
    
    def test_income_tax_with_loss(self, tax_calculator):
        """测试亏损情况"""
        result = tax_calculator.calculate_income_tax(
            total_income=5000000,
            total_deductions=6000000
        )
        
        # 应纳税所得额为负，应纳税额为0
        assert result['应纳税所得额'] < 0
        assert result['应纳税额'] == 0
    
    def test_income_tax_high_tech(self, tax_calculator):
        """测试高新技术企业（15%税率）"""
        result = tax_calculator.calculate_income_tax(
            total_income=10000000,
            total_deductions=8000000,
            is_high_tech=True
        )
        
        # 高新技术企业税率 15%
        assert float(result['适用税率']) == pytest.approx(0.15, rel=1e-2)
        assert result['应纳税额'] == pytest.approx(300000, rel=1e-2)
    
    def test_income_tax_negative_income(self, tax_calculator):
        """测试负收入"""
        with pytest.raises(ValidationError):
            tax_calculator.calculate_income_tax(
                total_income=-100000,
                total_deductions=50000
            )


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
