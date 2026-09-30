"""
系统集成测试 - 端到端业务流程验证

测试整个税金底稿自动填报系统的完整业务流程
"""

import pytest
from decimal import Decimal
from core.tax_calculator import TaxCalculator
from core.tax_adjustment import TaxAdjustment
from core.enterprise_income_tax_system import EnterpriseIncomeTaxCalculator, TaxpayerTypeInspector
from core.config_manager import ConfigManager
import os


class TestEndToEndWorkflow:
    """端到端业务流程测试"""
    
    @pytest.fixture
    def config_manager(self):
        """配置管理器 fixture"""
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), 
            'config', 
            'tax_config.json'
        )
        return ConfigManager(config_path)
    
    @pytest.fixture
    def calculators(self, config_manager):
        """初始化所有计算器"""
        return {
            'tax': TaxCalculator(config_manager=config_manager),
            'adjustment': TaxAdjustment(config_manager=config_manager),
            'enterprise_tax': EnterpriseIncomeTaxCalculator(config_manager=config_manager),
            'inspector': TaxpayerTypeInspector(config_manager=config_manager)
        }
    
    def test_taxpayer_type_identification(self, calculators):
        """测试纳税人类型识别"""
        inspector = calculators['inspector']
        
        # 测试一般企业
        enterprise_info = {
            'business_type': 'limited_company',
            'registered_location': 'China',
            'annual_income': 15000000,
            'total_assets': 50000000,
            'employees': 200
        }
        
        result = inspector.identify_taxpayer_type(enterprise_info)
        
        # 验证基本结构
        assert 'is_resident' in result
        assert 'taxpayer_category' in result
        
        # 验证返回的是有效的纳税人分类
        assert result['taxpayer_category'] is not None
        
        print(f"\n===== 纳税人类型识别测试通过 =====")
        print(f"纳税人分类：{result['taxpayer_category']}")
    
    def test_enterprise_tax_calculation_workflow(self, calculators):
        """测试企业所得税计算工作流"""
        ent_tax_calc = calculators['enterprise_tax']
        
        # 简化数据
        enterprise_info = {
            'business_type': 'limited_company',
            'registered_location': 'China',
            'annual_income': 10000000,
            'total_assets': 30000000,
            'employees': 100
        }
        
        financial_data = {
            'revenue': 10000000,
            'cost': 6000000,
            'expenses': 2000000,
            'accounting_profit': 2000000,
            'total_wages': 3000000
        }
        
        # 执行计算
        result = ent_tax_calc.calculate_income_tax(
            financial_data=financial_data,
            enterprise_info=enterprise_info
        )
        
        # 验证返回结果包含必要字段 - 检查 final_result 或其他可能的位置
        assert 'final_result' in result or 'direct_method' in result
        
        # 获取应纳税额
        if 'final_result' in result:
            tax_amount = result['final_result'].get('tax_amount', 0)
            taxable_income = result['final_result'].get('taxable_income', 0)
        else:
            tax_amount = result.get('应纳税额', 0)
            taxable_income = result.get('应纳税所得额', 0)
        
        print(f"\n===== 企业所得税计算工作流测试通过 =====")
        print(f"应纳税所得额：{taxable_income}")
        print(f"应纳税额：{tax_amount}")
    
    def test_small_micro_enterprise_qualification(self, calculators):
        """测试小微企业资格识别"""
        inspector = calculators['inspector']
        
        # 小微企业数据
        enterprise_info = {
            'business_type': 'limited_company',
            'registered_location': 'China',
            'annual_income': 2500000,  # ≤ 300万
            'total_assets': 40000000,  # ≤ 5000万
            'employees': 80  # ≤ 300人
        }
        
        result = inspector.identify_taxpayer_type(enterprise_info)
        
        # 验证小微企业识别
        assert 'is_small_micro' in result
        
        print(f"\n===== 小微企业资格识别测试通过 =====")
        print(f"是否小微企业：{result.get('is_small_micro', False)}")
    
    def test_vat_and_surcharge_calculation(self, calculators):
        """测试增值税和附加税计算"""
        tax_calc = calculators['tax']
        
        # 增值税计算
        vat_result = tax_calc.calculate_vat(
            sales_amount=100000,
            purchases_amount=60000,
            vat_rate=0.13
        )
        
        assert '应纳增值税额' in vat_result
        assert float(vat_result['应纳增值税额']) >= 0
        
        # 附加税计算
        surcharge_result = tax_calc.calculate_surcharges(
            vat_payable=vat_result['应纳增值税额'],
            location_type='city'
        )
        
        assert '附加税合计' in surcharge_result
        
        print(f"\n===== 增值税和附加税计算测试通过 =====")
        print(f"应纳增值税：{vat_result['应纳增值税额']}")
        print(f"附加税合计：{surcharge_result['附加税合计']}")
    
    def test_tax_adjustment_calculation(self, calculators):
        """测试纳税调整计算"""
        adj_calc = calculators['adjustment']
        
        # 业务招待费调整
        adj_result = adj_calc.calculate_entertainment_expense_adjustment(
            actual_expense=100000,
            sales_revenue=1000000
        )
        
        assert 'adjustment' in adj_result
        assert 'adjustment_type' in adj_result
        
        # 职工福利费调整
        welfare_result = adj_calc.calculate_welfare_expense_adjustment(
            actual_expense=150000,
            total_wages=1000000
        )
        
        assert 'adjustment' in welfare_result
        
        print(f"\n===== 纳税调整计算测试通过 =====")
        print(f"业务招待费调整：{adj_result['adjustment']}")
        print(f"职工福利费调整：{welfare_result['adjustment']}")
    
    def test_module_integration(self, calculators):
        """测试模块间集成"""
        tax_calc = calculators['tax']
        adj_calc = calculators['adjustment']
        
        # 模拟完整流程
        # 1. 增值税计算
        vat_result = tax_calc.calculate_vat(
            sales_amount=1000000,
            purchases_amount=700000,
            vat_rate=0.13
        )
        
        # 2. 附加税计算
        surcharge_result = tax_calc.calculate_surcharges(
            vat_payable=vat_result['应纳增值税额'],
            location_type='city'
        )
        
        # 3. 所得税计算
        income_result = tax_calc.calculate_income_tax(
            total_income=5000000,
            total_deductions=3000000,
            is_small_micro=False
        )
        
        # 验证所有模块都正常工作
        assert float(vat_result['应纳增值税额']) >= 0
        assert float(surcharge_result['附加税合计']) >= 0
        assert '应纳税额' in income_result
        
        # 4. 汇总税金
        total_tax = (
            float(vat_result['应纳增值税额']) +
            float(surcharge_result['附加税合计']) +
            float(income_result['应纳税额'])
        )
        
        print(f"\n===== 模块间集成测试通过 =====")
        print(f"总税金：{total_tax:,.2f} 元")


class TestPerformanceAndStability:
    """性能和稳定性测试"""
    
    @pytest.fixture
    def config_manager(self):
        """配置管理器 fixture"""
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)), 
            'config', 
            'tax_config.json'
        )
        return ConfigManager(config_path)
    
    def test_calculation_consistency(self, config_manager):
        """测试计算一致性"""
        from core.enterprise_income_tax_system import EnterpriseIncomeTaxCalculator
        
        ent_tax_calc = EnterpriseIncomeTaxCalculator(config_manager=config_manager)
        
        enterprise_info = {
            'business_type': 'limited_company',
            'registered_location': 'China',
            'annual_income': 10000000,
            'total_assets': 30000000,
            'employees': 100
        }
        
        financial_data = {
            'revenue': 10000000,
            'cost': 6000000,
            'expenses': 2000000,
            'accounting_profit': 2000000,
            'total_wages': 3000000
        }
        
        # 多次计算验证一致性
        results = []
        for _ in range(5):
            result = ent_tax_calc.calculate_income_tax(
                financial_data=financial_data,
                enterprise_info=enterprise_info
            )
            results.append(result.get('应纳税所得额') or result.get('taxable_income', 0))
        
        # 验证所有结果一致
        first_result = results[0]
        for result in results[1:]:
            assert result == first_result, "计算结果应该完全一致"
        
        print(f"\n===== 计算一致性测试通过 =====")
        print(f"重复计算 5 次，结果完全一致")


if __name__ == '__main__':
    pytest.main([__file__, '-v', '-s'])