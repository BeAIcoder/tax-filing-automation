#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理器单元测试
测试 ConfigManager 类的所有方法
"""

import pytest
import sys
import os
import tempfile
import json
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.config_manager import ConfigManager
from core.exceptions import ConfigurationError


class TestConfigManager:
    """配置管理器测试类"""
    
    @pytest.fixture
    def valid_config_data(self):
        """有效配置数据"""
        return {
            "version": "1.0.0",
            "tax_rates": {
                "vat": {
                    "description": "增值税税率",
                    "rates": {
                        "general": 0.13,
                        "simplified": 0.03,
                        "small_scale": 0.01
                    }
                },
                "income_tax": {
                    "description": "企业所得税税率",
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
                    "description": "附加税费率",
                    "rates": {
                        "urban_construction": {
                            "city": 0.07,
                            "county": 0.05,
                            "town": 0.01
                        },
                        "education_surcharge": 0.03,
                        "local_education_surcharge": 0.02
                    }
                }
            },
            "deduction_limits": {
                "description": "扣除限额比例",
                "limits": {
                    "entertainment_expense": {
                        "rate1": 0.6,
                        "rate2": 0.005
                    },
                    "advertising_expense": {
                        "rate": 0.15
                    }
                }
            }
        }
    
    @pytest.fixture
    def temp_config_file(self, valid_config_data):
        """创建临时配置文件"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(valid_config_data, f, ensure_ascii=False, indent=2)
            temp_path = f.name
        
        yield temp_path
        
        # 清理
        if os.path.exists(temp_path):
            os.remove(temp_path)
    
    def test_load_valid_config(self, temp_config_file):
        """测试加载有效配置"""
        config_manager = ConfigManager(temp_config_file)
        
        config = config_manager.get_config()
        assert config is not None
        assert 'tax_rates' in config
        assert 'deduction_limits' in config
    
    def test_get_vat_rate(self, temp_config_file):
        """测试获取增值税率"""
        config_manager = ConfigManager(temp_config_file)
        
        # 获取一般纳税人税率
        rate = config_manager.get_vat_rate('general')
        assert rate == 0.13
        
        # 获取小规模纳税人税率
        rate = config_manager.get_vat_rate('simplified')
        assert rate == 0.03
        
        # 获取不存在的税率类型（应返回默认值）
        rate = config_manager.get_vat_rate('nonexistent')
        assert rate == 0.13  # 默认返回13%
    
    def test_get_income_tax_rate(self, temp_config_file):
        """测试获取企业所得税率"""
        config_manager = ConfigManager(temp_config_file)
        
        # 获取一般企业税率
        rate = config_manager.get_income_tax_rate('standard')
        assert rate == 0.25
        
        # 获取高新技术企业税率
        rate = config_manager.get_income_tax_rate('high_tech')
        assert rate == 0.15
        
        # 默认税率
        rate = config_manager.get_income_tax_rate('other')
        assert rate == 0.25
    
    def test_get_small_micro_tax_rates(self, temp_config_file):
        """测试获取小微企业分档税率"""
        config_manager = ConfigManager(temp_config_file)
        
        rates = config_manager.get_small_micro_tax_rates()
        
        assert 'tier1' in rates
        assert 'tier2' in rates
        assert rates['tier1']['threshold'] == 1000000
        assert rates['tier1']['rate'] == 0.025
        assert rates['tier2']['threshold'] == 3000000
        assert rates['tier2']['rate'] == 0.05
    
    def test_get_surcharge_rate(self, temp_config_file):
        """测试获取附加税率"""
        config_manager = ConfigManager(temp_config_file)
        
        # 城建税（市区）
        rate = config_manager.get_surcharge_rate('urban_construction', 'city')
        assert rate == 0.07
        
        # 城建税（县镇）
        rate = config_manager.get_surcharge_rate('urban_construction', 'county')
        assert rate == 0.05
        
        # 教育费附加
        rate = config_manager.get_surcharge_rate('education_surcharge')
        assert rate == 0.03
        
        # 地方教育附加
        rate = config_manager.get_surcharge_rate('local_education_surcharge')
        assert rate == 0.02
    
    def test_get_deduction_limit(self, temp_config_file):
        """测试获取扣除限额配置"""
        config_manager = ConfigManager(temp_config_file)
        
        # 业务招待费
        limit = config_manager.get_deduction_limit('entertainment_expense')
        assert limit['rate1'] == 0.6
        assert limit['rate2'] == 0.005
        
        # 广告费
        limit = config_manager.get_deduction_limit('advertising_expense')
        assert limit['rate'] == 0.15
    
    def test_invalid_config_path(self):
        """测试无效配置路径"""
        from core.exceptions import ConfigurationError
        with pytest.raises(ConfigurationError):
            ConfigManager('/nonexistent/path/config.json')
    
    def test_malformed_config(self):
        """测试格式错误的配置文件"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False, encoding='utf-8') as f:
            f.write('{"invalid": json}')  # 格式错误的JSON
            temp_path = f.name
        
        try:
            with pytest.raises(Exception):  # JSON解析错误
                ConfigManager(temp_path)
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)
    
    def test_validate_numeric_field(self):
        """测试数值字段验证"""
        # 正常数值
        result = ConfigManager.validate_numeric_field(123.45, 'test_field')
        assert result == 123.45
        
        # 字符串数值
        result = ConfigManager.validate_numeric_field('100,000.50', 'test_field')
        assert result == pytest.approx(100000.50, rel=1e-2)
        
        # None值
        result = ConfigManager.validate_numeric_field(None, 'test_field')
        assert result == 0.0
        
        # 空字符串
        result = ConfigManager.validate_numeric_field('', 'test_field')
        assert result == 0.0
    
    def test_validate_required_fields(self):
        """测试必填字段验证"""
        # 完整数据
        data = {'field1': 'value1', 'field2': 'value2'}
        ConfigManager.validate_required_fields(data, ['field1', 'field2'])  # 不应抛出异常
        
        # 缺少字段
        with pytest.raises(ValueError, match="缺少必填字段"):
            ConfigManager.validate_required_fields(data, ['field1', 'field3'])
    
    def test_reload_config(self, temp_config_file, valid_config_data):
        """测试重新加载配置"""
        config_manager = ConfigManager(temp_config_file)
        
        # 修改配置文件
        valid_config_data['tax_rates']['vat']['rates']['general'] = 0.15
        with open(temp_config_file, 'w', encoding='utf-8') as f:
            json.dump(valid_config_data, f, ensure_ascii=False, indent=2)
        
        # 重新加载
        config_manager.reload_config()
        
        # 验证新值
        rate = config_manager.get_vat_rate('general')
        assert rate == 0.15


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
