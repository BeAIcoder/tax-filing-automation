# -*- coding: utf-8 -*-
"""
税金计算模块
提供增值税、企业所得税、附加税等税种计算功能
"""

from decimal import Decimal
from typing import Dict, Any, Optional, Tuple
import logging
from pathlib import Path

from tax_core.config.manager import ConfigManager
from tax_core.exceptions import TaxCalculationError, ValidationError
from tax_core.calculators.disabled_persons_guarantee import DisabledPersonsGuarantee
from tax_core.calculators.enterprise_income_tax import EnterpriseIncomeTaxCalculator
from tax_core.helpers import round_money, calculate_percentage, safe_float
from tax_core.review import review_required

logger = logging.getLogger(__name__)


class TaxCalculator:
    """
    税金计算器类
    提供各类税金的计算功能
    """

    def __init__(self, config_path: Optional[str] = None, config_manager: Optional[ConfigManager] = None):
        """
        初始化税金计算器

        Args:
            config_path: 配置文件路径
            config_manager: 配置管理器实例（可选，如果提供则使用此实例而不是创建新的）
        """
        if config_manager is not None:
            self.config = config_manager
        else:
            self.config = ConfigManager(config_path)
        self._enterprise_calc = EnterpriseIncomeTaxCalculator(config_manager=self.config)

    @review_required("增值税计算 — 税率适用、进项抵扣逻辑需人工确认")
    def calculate_vat(
        self,
        sales_amount: float = 0,
        purchases_amount: float = 0,
        vat_rate: float = None,
        rate_type: str = "general",
        is_tax_included: bool = True,
    ) -> Dict[str, Any]:
        """
        计算增值税（支持含税和不含税两种模式）

        Args:
            sales_amount: 销售额（含税或不含税，由is_tax_included决定）
            purchases_amount: 采购额（含税或不含税，由is_tax_included决定）
            vat_rate: 增值税率（可选，默认从配置中读取）
            rate_type: 税率类型 (general/simplified/small_scale)
            is_tax_included: 金额是否含税（默认True）

        Returns:
            dict: 包含销项税额、进项税额、应纳增值税额等信息

        Raises:
            ValidationError: 参数验证失败时抛出
        """
        # 参数验证
        if sales_amount < 0:
            raise ValidationError("销售额不能为负数", "sales_amount", sales_amount)
        if purchases_amount < 0:
            raise ValidationError(
                "采购额不能为负数", "purchases_amount", purchases_amount
            )

        # 获取税率
        if vat_rate is None:
            vat_rate = self.config.get_vat_rate(rate_type)

        # 验证税率
        if not 0 <= vat_rate <= 1:
            raise ValidationError(f"税率必须在0-1之间", "vat_rate", vat_rate)

        rate = Decimal(str(vat_rate))

        if is_tax_included:
            # 含税金额转不含税
            sales_taxable = self.convert_to_excluding_tax(sales_amount, rate_type)
            purchases_taxable = self.convert_to_excluding_tax(
                purchases_amount, rate_type
            )

            output_tax = sales_taxable["tax_amount"]
            input_tax = purchases_taxable["tax_amount"]
            sales_excluded = sales_taxable["excluding_tax_amount"]
            purchases_excluded = purchases_taxable["excluding_tax_amount"]
        else:
            # 不含税金额直接计算
            sales_excluded = Decimal(str(sales_amount))
            purchases_excluded = Decimal(str(purchases_amount))
            output_tax = round_money(sales_excluded * rate)
            input_tax = round_money(purchases_excluded * rate)

        # 计算应纳增值税
        vat_payable = output_tax - input_tax

        result = {
            "销项税额": round_money(output_tax),
            "进项税额": round_money(input_tax),
            "应纳增值税额": round_money(vat_payable)
            if vat_payable > 0
            else Decimal("0.00"),
            "留抵税额": round_money(abs(vat_payable))
            if vat_payable < 0
            else Decimal("0.00"),
            "销售不含税金额": round_money(sales_excluded),
            "采购不含税金额": round_money(purchases_excluded),
            "适用税率": Decimal(str(vat_rate)),
            "rate_type": rate_type,
        }

        logger.info(
            f"增值税计算完成: 销项{result['销项税额']}, 进项{result['进项税额']}, 应纳{result['应纳增值税额']}"
        )

        return result

    def convert_to_excluding_tax(
        self, including_tax_amount: float, rate_type: str = "general"
    ) -> Dict[str, Decimal]:
        """
        含税金额转换为不含税金额

        Args:
            including_tax_amount: 含税金额
            rate_type: 税率类型

        Returns:
            dict: 包含不含税金额、税额、税率等信息
        """
        rate = self.config.get_vat_rate(rate_type)
        total = Decimal(str(including_tax_amount))
        divisor = Decimal("1") + Decimal(str(rate))
        excluding_tax = round_money(total / divisor)
        tax_amount = round_money(total - excluding_tax)

        return {
            "including_tax_amount": round_money(total),
            "excluding_tax_amount": excluding_tax,
            "tax_rate": Decimal(str(rate)),
            "tax_amount": tax_amount,
            "rate_type": rate_type,
        }

    def calculate_vat_payable(
        self, output_tax: float, input_tax: float
    ) -> Dict[str, Decimal]:
        """
        计算应纳增值税

        Args:
            output_tax: 销项税额
            input_tax: 进项税额

        Returns:
            dict: 包含应纳增值税等信息
        """
        output = Decimal(str(output_tax))
        input_val = Decimal(str(input_tax))
        payable = output - input_val

        return {
            "output_tax": round_money(output),
            "input_tax": round_money(input_val),
            "vat_payable": round_money(payable) if payable > 0 else Decimal("0.00"),
            "excess_input_tax": round_money(abs(payable))
            if payable < 0
            else Decimal("0.00"),
        }

    @review_required("附加税计算 — 城建税率区域适用需人工确认")
    def calculate_surcharges(
        self, vat_payable: float, location_type: str = "city"
    ) -> Dict[str, Any]:
        """
        计算附加税（城建税、教育费附加、地方教育附加）

        Args:
            vat_payable: 应纳增值税额
            location_type: 地区类型 (city/county/town)

        Returns:
            dict: 包含各类附加税金额

        Raises:
            ValidationError: 参数验证失败时抛出
        """
        # 参数验证
        if vat_payable < 0:
            logger.warning("应纳增值税额为负数(%s), 将按0计算附加税", vat_payable)
            vat_payable = 0

        base = Decimal(str(vat_payable))

        # 城建税
        urban_rate = self.config.get_surcharge_rate("urban_construction", location_type)
        urban_tax = round_money(base * Decimal(str(urban_rate)))

        # 教育费附加
        edu_rate = self.config.get_surcharge_rate("education_surcharge")
        edu_tax = round_money(base * Decimal(str(edu_rate)))

        # 地方教育附加
        local_edu_rate = self.config.get_surcharge_rate("local_education_surcharge")
        local_edu_tax = round_money(base * Decimal(str(local_edu_rate)))

        total_surcharge = urban_tax + edu_tax + local_edu_tax

        result = {
            "城市维护建设税": urban_tax,
            "城建税率": Decimal(str(urban_rate)),
            "教育费附加": edu_tax,
            "教育费附加率": Decimal(str(edu_rate)),
            "地方教育附加": local_edu_tax,
            "地方教育附加率": Decimal(str(local_edu_rate)),
            "附加税合计": total_surcharge,
            "增值税基数": round_money(base),
            "地区类型": location_type,
        }

        logger.info("附加税计算完成: 合计%s", total_surcharge)

        return result

    @review_required("企业所得税计算 — 小微分档、高新优惠适用需人工确认")
    def calculate_income_tax(
        self,
        total_income: float,
        total_deductions: float = 0,
        is_small_micro: bool = False,
        is_high_tech: bool = False,
    ) -> Dict[str, Any]:
        """
        计算企业所得税

        Args:
            total_income: 收入总额
            total_deductions: 扣除项目总额
            is_small_micro: 是否小微企业
            is_high_tech: 是否高新技术企业

        Returns:
            dict: 包含应纳企业所得税等信息

        Raises:
            ValidationError: 参数验证失败时抛出
        """
        # 参数验证
        if total_income < 0:
            raise ValidationError("收入总额不能为负数", "total_income", total_income)
        if total_deductions < 0:
            raise ValidationError(
                "扣除总额不能为负数", "total_deductions", total_deductions
            )

        income = Decimal(str(total_income))
        deductions = Decimal(str(total_deductions))

        # 计算应纳税所得额
        taxable_income = income - deductions

        if taxable_income <= 0:
            # 亏损或零利润
            result = {
                "应纳税所得额": round_money(taxable_income),
                "适用税率": Decimal("0.00"),
                "应纳税额": Decimal("0.00"),
                "实际税负": Decimal("0.00"),
                "纳税类型": "亏损",
                "收入总额": round_money(income),
                "扣除总额": round_money(deductions),
                "tier_info": None,
            }
            logger.info("企业所得税计算完成: 亏损%s, 无需缴税", taxable_income)
            return result

        if is_high_tech and not is_small_micro:
            # 高新技术企业 15%
            rate = self.config.get_income_tax_rate("high_tech")
            tax_amount = round_money(taxable_income * Decimal(str(rate)))
            result = {
                "应纳税所得额": round_money(taxable_income),
                "适用税率": Decimal(str(rate)),
                "应纳税额": tax_amount,
                "实际税负": Decimal(str(rate)),
                "纳税类型": "高新技术企业",
                "收入总额": round_money(income),
                "扣除总额": round_money(deductions),
                "tier_info": None,
            }
        elif is_small_micro:
            # 小微企业分档计算
            result = self._calculate_small_micro_tax(taxable_income)
            result["收入总额"] = round_money(income)
            result["扣除总额"] = round_money(deductions)
        else:
            # 一般企业 25%
            rate = self.config.get_income_tax_rate("standard")
            tax_amount = round_money(taxable_income * Decimal(str(rate)))
            result = {
                "应纳税所得额": round_money(taxable_income),
                "适用税率": Decimal(str(rate)),
                "应纳税额": tax_amount,
                "实际税负": Decimal(str(rate)),
                "纳税类型": "一般企业",
                "收入总额": round_money(income),
                "扣除总额": round_money(deductions),
                "tier_info": None,
            }

        logger.info(
            f"企业所得税计算完成: 应纳税所得额{result['应纳税所得额']}, 应纳税额{result['应纳税额']}"
        )

        return result

    def _calculate_small_micro_tax(self, taxable_income: Decimal) -> Dict[str, Any]:
        """
        计算小微企业应纳企业所得税（分档优惠）

        小微企业优惠政策（2023年起）：
        - 年应纳税所得额 ≤ 100万：实际税率 2.5%
        - 100万 < 年应纳税所得额 ≤ 300万：实际税率 5%
        - 年应纳税所得额 > 300万：按 25% 计算（不再享受小微优惠）

        Args:
            taxable_income: 应纳税所得额

        Returns:
            dict: 包含税额和分档信息
        """
        tier_rates = self.config.get_small_micro_tax_rates()
        tier1_limit = Decimal(str(tier_rates["tier1"]["threshold"]))
        tier2_limit = Decimal(str(tier_rates["tier2"]["threshold"]))
        tier1_rate = Decimal(str(tier_rates["tier1"]["rate"]))
        tier2_rate = Decimal(str(tier_rates["tier2"]["rate"]))

        tax_amount = Decimal("0.00")
        tier_info = []

        if taxable_income <= tier1_limit:
            # 第一档：100万及以下，实际税率2.5%
            tax_amount = round_money(taxable_income * tier1_rate)
            tier_info.append(
                {
                    "档次": 1,
                    "范围": f"0 - {tier1_limit:,.2f}元",
                    "金额": round_money(taxable_income),
                    "税率": tier1_rate,
                    "税额": tax_amount,
                }
            )
            effective_rate = tier1_rate

        elif taxable_income <= tier2_limit:
            # 第一档：100万及以下部分
            tier1_tax = round_money(tier1_limit * tier1_rate)
            tier1_amount = tier1_limit
            tier_info.append(
                {
                    "档次": 1,
                    "范围": f"0 - {tier1_limit:,.2f}元",
                    "金额": tier1_amount,
                    "税率": tier1_rate,
                    "税额": tier1_tax,
                }
            )

            # 第二档：100万-300万部分
            tier2_income = taxable_income - tier1_limit
            tier2_tax = round_money(tier2_income * tier2_rate)
            tier_info.append(
                {
                    "档次": 2,
                    "范围": f"{tier1_limit:,.2f} - {tier2_limit:,.2f}元",
                    "金额": round_money(tier2_income),
                    "税率": tier2_rate,
                    "税额": tier2_tax,
                }
            )

            tax_amount = tier1_tax + tier2_tax
            effective_rate = (
                round_money(tax_amount / taxable_income)
                if taxable_income > 0
                else Decimal("0.00")
            )

        else:
            # 超过300万，按一般企业计算
            rate = self.config.get_income_tax_rate("standard")
            tax_amount = round_money(taxable_income * Decimal(str(rate)))
            tier_info.append(
                {
                    "档次": 0,
                    "范围": f"> {tier2_limit:,.2f}元（超出小微标准）",
                    "金额": round_money(taxable_income),
                    "税率": Decimal(str(rate)),
                    "税额": tax_amount,
                }
            )
            effective_rate = Decimal(str(rate))

        return {
            "应纳税所得额": round_money(taxable_income),
            "应纳税额": tax_amount,
            "适用税率": effective_rate,
            "实际税负": effective_rate,
            "纳税类型": "小微企业",
            "tier_info": tier_info,
        }

    def calculate_income_tax_advanced(
        self,
        financial_data: Dict[str, Any],
        enterprise_info: Dict[str, Any],
    ) -> Dict[str, Any]:
        return self._enterprise_calc.calculate_income_tax(financial_data, enterprise_info)

    def check_small_micro_qualification(
        self, annual_income: float, total_assets: float, employees: int
    ) -> Dict[str, Any]:
        """
        检查是否符合小微企业标准

        小微企业标准：
        - 年应纳税所得额 ≤ 300万
        - 资产总额 ≤ 5000万
        - 从业人数 ≤ 300人

        Args:
            annual_income: 年应纳税所得额
            total_assets: 资产总额
            employees: 从业人数

        Returns:
            dict: 包含是否符合标准及各项指标
        """
        policy = self.config.get_small_micro_policy()

        income_threshold = Decimal(str(policy.get("annual_income_threshold", 3000000)))
        asset_threshold = Decimal(str(policy.get("asset_threshold", 50000000)))
        employee_threshold = policy.get("employee_threshold", 300)

        income_ok = Decimal(str(annual_income)) <= income_threshold
        asset_ok = Decimal(str(total_assets)) <= asset_threshold
        employee_ok = employees <= employee_threshold
        qualified = income_ok and asset_ok and employee_ok

        return {
            "qualified": qualified,
            "annual_income": round_money(annual_income),
            "income_threshold": income_threshold,
            "income_ok": income_ok,
            "total_assets": round_money(total_assets),
            "asset_threshold": asset_threshold,
            "asset_ok": asset_ok,
            "employees": employees,
            "employee_threshold": employee_threshold,
            "employee_ok": employee_ok,
        }

    def calculate_stamp_duty(
        self, contract_type: str, contract_amount: float
    ) -> Dict[str, Decimal]:
        """
        计算印花税

        Args:
            contract_type: 合同类型 (purchase_sale/processing/construction 等)
            contract_amount: 合同金额

        Returns:
            dict: 包含印花税金额
        """
        rate = self.config.get_stamp_duty_rate(contract_type)
        amount = Decimal(str(contract_amount))
        duty = round_money(amount * Decimal(str(rate)))

        return {
            "contract_type": contract_type,
            "contract_amount": round_money(amount),
            "stamp_duty_rate": Decimal(str(rate)),
            "stamp_duty": duty,
        }

    def calculate_disabled_persons_guarantee(
        self,
        previous_year_employees: int,
        actual_disabled_employees: int,
        previous_year_average_wage: float,
    ) -> Dict[str, Any]:
        """
        计算残疾人就业保障金

        Args:
            previous_year_employees: 上年用人单位在职职工人数
            actual_disabled_employees: 上年用人单位实际安排的残疾人就业人数
            previous_year_average_wage: 上年用人单位在职职工年平均工资

        Returns:
            dict: 包含残保金计算结果
        """
        dpf = DisabledPersonsGuarantee(config_manager=self.config)
        return dpf.calculate_disabled_persons_guarantee(
            previous_year_employees,
            actual_disabled_employees,
            previous_year_average_wage,
        )

    def calculate_all_taxes(
        self, financial_data: Dict[str, Any], location_type: str = "city"
    ) -> Dict[str, Any]:
        """
        综合计算所有税金

        Args:
            financial_data: 财务数据字典，包含:
                - output_tax: 销项税额
                - input_tax: 进项税额
                - taxable_income: 应纳税所得额
                - is_small_micro: 是否小微企业
                - is_high_tech: 是否高新技术企业
                - contracts: 合同列表（用于印花税计算）
            location_type: 地区类型

        Returns:
            dict: 包含所有税金计算结果
        """
        result = {}

        # 增值税
        output_tax = financial_data.get("output_tax", 0)
        input_tax = financial_data.get("input_tax", 0)
        result["vat"] = self.calculate_vat_payable(output_tax, input_tax)

        # 附加税
        vat_payable = float(result["vat"]["vat_payable"])
        result["surcharges"] = self.calculate_surcharges(vat_payable, location_type)

        # 企业所得税
        taxable_income = financial_data.get("taxable_income", 0)
        is_small_micro = financial_data.get("is_small_micro", False)
        is_high_tech = financial_data.get("is_high_tech", False)
        result["income_tax"] = self.calculate_income_tax(
            total_income=taxable_income,
            total_deductions=0,
            is_small_micro=is_small_micro,
            is_high_tech=is_high_tech,
        )

        # 印花税
        contracts = financial_data.get("contracts", [])
        result["stamp_duty"] = {"items": [], "total": Decimal("0.00")}
        total_stamp_duty = Decimal("0.00")
        for contract in contracts:
            duty_result = self.calculate_stamp_duty(
                contract.get("type", "purchase_sale"), contract.get("amount", 0)
            )
            result["stamp_duty"]["items"].append(duty_result)
            total_stamp_duty += duty_result["stamp_duty"]
        result["stamp_duty"]["total"] = round_money(total_stamp_duty)

        # 残疾人就业保障金
        employees = financial_data.get("employees", 0)
        disabled_employees = financial_data.get("disabled_employees", 0)
        avg_wage = financial_data.get("average_wage", 0)
        dpf_result = self.calculate_disabled_persons_guarantee(
            employees, disabled_employees, avg_wage
        )
        result["disabled_persons_guarantee"] = dpf_result

        # 合计
        result["total_tax"] = round_money(
            result["vat"]["vat_payable"]
            + result["surcharges"]["total_surcharge"]
            + result["income_tax"]["tax_amount"]
            + result["stamp_duty"]["total"]
            + dpf_result.get("guarantee_fund", Decimal("0.00"))
        )

        return result
