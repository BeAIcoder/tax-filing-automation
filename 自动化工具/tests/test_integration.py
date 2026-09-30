#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
集成测试
"""

import pytest
import sys
import os
import tempfile
import json

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.tax_calculator import TaxCalculator
from core.tax_adjustment import TaxAdjustmentCalculator
from core.config_manager import ConfigManager


class TestIntegration:
    """集成测试类"""
    
    @pytest.fixture
    def temp_config_file(self):
        """创建临时配置文件"""
        config_data = {
            "version": "1.0.0",
            "tax_rates": {
                "vat": {
                    "rates": {
                        "general": 0.13,
                        "simplified": 0.03,
                        "small_scale": 0.01
                    }
                },
                "income_tax": {
                    "rates": {
                        "standard": 0.25,
                        "high_tech": 0.15,
                        "small_micro": {
                            "tier1": {
                                "threshold": 1000000,
                                "rate": 0.025
                            },
                            "tier2": {
                                "threshold": 3000000,
                                "rate": 0.05
                            }
                        }
                    }
                },
                "surcharges": {
                    "rates": {
                        "urban_construction": {
                            "city": 0.07,
                            "county": 0.05,
                            "town": 0.01
                        },
                        "education_surcharge": 0.03,
                        "local_education_surcharge": 0.02
                    }
                },
                "stamp_duty": {
                    "rates": {
                        "purchase_sale": 0.0003
                    }
                }
            },
            "deduction_limits": {
                "limits": {
                    "entertainment_expense": {
                        "rate1": 0.6,
                        "rate2": 0.005
                    },
                    "advertising_expense": {
                        "rate": 0.15
                    },
                    "welfare_expense": {
                        "rate": 0.14
                    },
                    "union_expense": {
                        "rate": 0.02
                    },
                    "education_expense": {
                        "rate": 0.08
                    },
                    "donation_expense": {
                        "rate": 0.12
                    },
                    "rd_deduction": {
                        "rate": 1.0
                    }
                }
            }
        }
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(config_data, f, ensure_ascii=False, indent=2)
            temp_path = f.name
        
        yield temp_path
        
        # 清理
        if os.path.exists(temp_path):
            os.remove(temp_path)
    
    @pytest.fixture
    def financial_data(self):
        """模拟财务数据"""
        return {
            'revenue': 10000000,  # 营业收入1000万
            'total_wages': 2000000,  # 工资总额200万
            'sales': {'amount': 2260000},  # 含税销售额226万
            'purchases': {'amount': 1130000},  # 含税采购额113万
            'vat_rate': 0.13,
            'income': {'total': 10000000},
            'expenses': {'total': 8000000},
            'entertainment_expense': {'amount': 100000},
            'advertising_expense': {'amount': 2000000, 'carryover': 0},
            'welfare_expense': {'amount': 300000},
            'union_expense': {'amount': 50000},
            'education_expense': {'amount': 200000},
            'donation_expense': {'amount': 150000},
            'rd_expense': {'amount': 500000},
            'accounting_profit': 2000000
        }
    
    def test_full_workflow(self, temp_config_file, financial_data):
        """测试完整工作流程"""
        # 1. 初始化配置管理器
        config_manager = ConfigManager(temp_config_file)
        
        # 2. 初始化计算器
        tax_calc = TaxCalculator(config_manager=config_manager)
        adj_calc = TaxAdjustmentCalculator(config_manager=config_manager)
        
        # 3. 计算增值税
        vat_result = tax_calc.calculate_vat(
            sales_amount=financial_data['sales']['amount'],
            purchases_amount=financial_data['purchases']['amount'],
            vat_rate=financial_data['vat_rate']
        )
        
        assert '销项税额' in vat_result
        assert '进项税额' in vat_result
        assert '应纳增值税额' in vat_result
        
        # 4. 计算附加税
        surcharge_result = tax_calc.calculate_surcharges(
            vat_payable=vat_result['应纳增值税额']
        )
        
        assert '附加税合计' in surcharge_result
        
        # 5. 计算企业所得税
        income_tax_result = tax_calc.calculate_income_tax(
            total_income=financial_data['income']['total'],
            total_deductions=financial_data['expenses']['total']
        )
        
        assert '应纳税额' in income_tax_result
        
        # 6. 计算各项纳税调整
        adjustments = {}
        
        # 业务招待费
        adjustments['业务招待费'] = adj_calc.calculate_entertainment_expense_adjustment(
            actual_expense=financial_data['entertainment_expense']['amount'],
            sales_revenue=financial_data['revenue']
        )
        
        # 广告费
        adjustments['广告费'] = adj_calc.calculate_advertising_expense_adjustment(
            actual_expense=financial_data['advertising_expense']['amount'],
            sales_revenue=financial_data['revenue'],
            previous_carry_forward=financial_data['advertising_expense']['carryover']
        )
        
        # 职工福利费
        adjustments['职工福利费'] = adj_calc.calculate_welfare_expense_adjustment(
            actual_expense=financial_data['welfare_expense']['amount'],
            total_wages=financial_data['total_wages']
        )
        
        # 工会经费
        adjustments['工会经费'] = adj_calc.calculate_union_expense_adjustment(
            actual_expense=financial_data['union_expense']['amount'],
            total_wages=financial_data['total_wages']
        )
        
        # 职工教育经费
        adjustments['职工教育经费'] = adj_calc.calculate_education_expense_adjustment(
            actual_expense=financial_data['education_expense']['amount'],
            total_wages=financial_data['total_wages'],
            previous_carry_forward=financial_data['education_expense'].get('carryover', 0)
        )
        
        # 捐赠支出
        adjustments['捐赠支出'] = adj_calc.calculate_donation_expense_adjustment(
            actual_expense=financial_data['donation_expense']['amount'],
            total_profit=financial_data['accounting_profit'],
            previous_carry_forward=financial_data['donation_expense'].get('carryover', 0)
        )
        
        # 研发费用加计扣除
        adjustments['研发费用'] = adj_calc.calculate_rd_deduction(
            actual_rd_expense=financial_data['rd_expense']['amount']
        )
        
        # 7. 汇总结果
        total_tax = (
            vat_result['应纳增值税额'] + 
            surcharge_result['附加税合计'] + 
            income_tax_result['应纳税额']
        )
        
        # 计算总调整额（调整额为负数表示调增，正数表示调减）
        total_adjustment = sum(
            float(adj.get('adjustment', 0)) for adj in adjustments.values()
        )
        
        print(f"\n===== 测试结果 =====")
        print(f"应纳增值税：{vat_result['应纳增值税额']:,.2f} 元")
        print(f"附加税：{surcharge_result['附加税合计']:,.2f} 元")
        print(f"企业所得税：{income_tax_result['应纳税额']:,.2f} 元")
        print(f"税金合计：{total_tax:,.2f} 元")
        print(f"纳税调整总额：{total_adjustment:,.2f} 元")
        
        # 验证关键指标
        assert total_tax > 0
        # 存在纳税调整（调整额不为 0）
        assert total_adjustment != 0
    
    def test_small_micro_enterprise_workflow(self, temp_config_file):
        """测试小微企业完整流程"""
        config_manager = ConfigManager(temp_config_file)
        tax_calc = TaxCalculator(config_manager=config_manager)
        
        # 小微企业，年应纳税所得额 250 万
        result = tax_calc.calculate_income_tax(
            total_income=3000000,
            total_deductions=500000,
            is_small_micro=True
        )
        
        # 验证享受小微优惠
        assert result['应纳税所得额'] == 2500000
        # 实际税负应低于标准税率 25%
        actual_tax_rate = float(result['应纳税额']) / float(result['应纳税所得额'])
        assert actual_tax_rate < 0.25
    
    def test_loss_enterprise_workflow(self, temp_config_file):
        """测试亏损企业流程"""
        config_manager = ConfigManager(temp_config_file)
        tax_calc = TaxCalculator(config_manager=config_manager)
        
        # 亏损企业
        result = tax_calc.calculate_income_tax(
            total_income=5000000,
            total_deductions=6000000
        )
        
        # 应纳税额为0
        assert result['应纳税所得额'] < 0
        assert result['应纳税额'] == 0


if __name__ == '__main__':
    pytest.main([__file__, '-v', '-s'])
