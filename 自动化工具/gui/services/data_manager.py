#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据管理服务
集中管理应用数据和状态
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, Callable, List
from decimal import Decimal


@dataclass
class AppData:
    """应用数据容器

    集中存储和管理应用的所有数据
    """

    # 文件路径
    input_file: Optional[str] = None
    template_file: Optional[str] = None
    output_dir: Optional[str] = None

    # 企业信息
    company_type: str = "一般企业"
    region: str = "市区"

    # 税务配置
    tax_config: Dict[str, Any] = field(default_factory=dict)

    # 计算结果
    tax_results: Dict[str, Any] = field(default_factory=dict)
    tax_summary: Dict[str, Any] = field(default_factory=dict)
    adjustment_results: Dict[str, Any] = field(default_factory=dict)
    financial_data: Dict[str, Any] = field(default_factory=dict)

    # 输出文件
    output_files: List[Dict[str, Any]] = field(default_factory=list)


class DataManager:
    """数据管理器

    提供统一的数据访问和管理接口
    """

    def __init__(self):
        self.data = AppData()
        self._data_listeners: Dict[str, List[Callable]] = {}
        self._global_listeners: List[Callable] = []

    def set(self, key: str, value: Any):
        """设置数据

        Args:
            key: 数据键名
            value: 数据值
        """
        if hasattr(self.data, key):
            old_value = getattr(self.data, key)
            setattr(self.data, key, value)
            self._notify_change(key, value, old_value)

    def get(self, key: str, default=None) -> Any:
        """获取数据

        Args:
            key: 数据键名
            default: 默认值

        Returns:
            数据值
        """
        return getattr(self.data, key, default)

    def get_all(self) -> AppData:
        """获取所有数据

        Returns:
            完整数据对象
        """
        return self.data

    def set_tax_config(self, config_name: str, value: Any):
        """设置税务配置

        Args:
            config_name: 配置名称
            value: 配置值
        """
        self.data.tax_config[config_name] = value
        self._notify_change(f"tax_config.{config_name}", value)

    def get_tax_config(self, config_name: str, default=None) -> Any:
        """获取税务配置

        Args:
            config_name: 配置名称
            default: 默认值

        Returns:
            配置值
        """
        return self.data.tax_config.get(config_name, default)

    def set_tax_result(self, tax_type: str, amount: Decimal):
        """设置税务计算结果

        Args:
            tax_type: 税种类型
            amount: 金额
        """
        self.data.tax_results[tax_type] = amount
        self._notify_change(f"tax_results.{tax_type}", amount)

    def get_tax_result(self, tax_type: str, default=Decimal('0.00')) -> Decimal:
        """获取税务计算结果

        Args:
            tax_type: 税种类型
            default: 默认值

        Returns:
            计算结果
        """
        return self.data.tax_results.get(tax_type, default)

    def add_output_file(self, file_info: Dict[str, Any]):
        """添加输出文件

        Args:
            file_info: 文件信息字典
        """
        self.data.output_files.append(file_info)
        self._notify_change("output_files", file_info)

    def clear_output_files(self):
        """清空输出文件列表"""
        self.data.output_files.clear()
        self._notify_change("output_files", [])

    def reset(self):
        """重置所有数据"""
        old_data = self.data
        self.data = AppData()
        self._notify_global_change(old_data, self.data)

    def on_change(self, key: str, callback: Callable):
        """注册数据变化回调

        Args:
            key: 数据键名
            callback: 回调函数，签名：callback(new_value, old_value)
        """
        if key not in self._data_listeners:
            self._data_listeners[key] = []
        self._data_listeners[key].append(callback)

    def on_any_change(self, callback: Callable):
        """注册全局数据变化回调

        Args:
            callback: 回调函数，签名：callback(key, new_value, old_value)
        """
        self._global_listeners.append(callback)

    def remove_listener(self, key: str, callback: Callable):
        """移除回调

        Args:
            key: 数据键名
            callback: 要移除的回调函数
        """
        if key in self._data_listeners and callback in self._data_listeners[key]:
            self._data_listeners[key].remove(callback)

    def _notify_change(self, key: str, new_value: Any, old_value: Any = None):
        """通知数据变化

        Args:
            key: 数据键名
            new_value: 新值
            old_value: 旧值
        """
        # 通知该键的监听器
        if key in self._data_listeners:
            for callback in self._data_listeners[key]:
                try:
                    callback(new_value, old_value)
                except Exception:
                    pass

        # 通知全局监听器
        for callback in self._global_listeners:
            try:
                callback(key, new_value, old_value)
            except Exception:
                pass

    def _notify_global_change(self, old_data: AppData, new_data: AppData):
        """通知全局数据变化

        Args:
            old_data: 旧数据
            new_data: 新数据
        """
        for callback in self._global_listeners:
            try:
                callback("*", new_data, old_data)
            except Exception:
                pass


from core.exceptions import ValidationError as _CoreValidationError

ValidationError = _CoreValidationError


class DataValidator:
    """数据验证器

    提供统一的数据验证接口
    """

    @staticmethod
    def validate_file_path(path: str, field_name: str = "文件路径") -> bool:
        """验证文件路径

        Args:
            path: 文件路径
            field_name: 字段名称

        Returns:
            是否有效

        Raises:
            ValidationError: 验证失败时
        """
        import os

        if not path:
            raise ValidationError(f"{field_name}不能为空", field_name)

        if not os.path.exists(path):
            raise ValidationError(f"{field_name}不存在: {path}", field_name)

        return True

    @staticmethod
    def validate_tax_rate(rate: str, field_name: str = "税率") -> bool:
        """验证税率格式

        Args:
            rate: 税率字符串（如 "13%"）
            field_name: 字段名称

        Returns:
            是否有效

        Raises:
            ValidationError: 验证失败时
        """
        if not rate:
            raise ValidationError(f"{field_name}不能为空", field_name)

        # 移除百分号
        rate_value = rate.rstrip('%')

        try:
            float_rate = float(rate_value)
            if float_rate < 0 or float_rate > 100:
                raise ValidationError(f"{field_name}必须在0-100之间", field_name)
        except ValueError:
            raise ValidationError(f"{field_name}格式无效: {rate}", field_name)

        return True

    @staticmethod
    def validate_number(value: str, min_value: float = None, max_value: float = None,
                        field_name: str = "数值") -> bool:
        """验证数值

        Args:
            value: 数值字符串
            min_value: 最小值
            max_value: 最大值
            field_name: 字段名称

        Returns:
            是否有效

        Raises:
            ValidationError: 验证失败时
        """
        try:
            num = float(value)

            if min_value is not None and num < min_value:
                raise ValidationError(f"{field_name}不能小于{min_value}", field_name)

            if max_value is not None and num > max_value:
                raise ValidationError(f"{field_name}不能大于{max_value}", field_name)

        except ValueError:
            raise ValidationError(f"{field_name}必须是有效的数值", field_name)

        return True
