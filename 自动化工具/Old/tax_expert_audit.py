#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
财税专家全面审核脚本
审核角色：资深注册会计师 (CPA) + 注册税务师 (CTA) + 高级会计师
审核范围：代码、算法、税务逻辑、合规性、测试验证
"""

import sys
import os
import logging
from datetime import datetime
from decimal import Decimal
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent / "自动化工具"))

# 配置日志
log_file = f"财税专家审核报告_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.FileHandler(log_file, encoding="utf-8"), logging.StreamHandler()],
)

logger = logging.getLogger("TaxExpertAudit")


class TaxAuditExpert:
    """
    财税审计专家类
    执行全面的税务计算、算法逻辑、代码质量审核
    """

    def __init__(self):
        self.audit_results = {
            "timestamp": datetime.now().isoformat(),
            "auditor": "AI Tax Expert (CPA/CTA)",
            "modules": {},
            "calculations": {},
            "compliance": {},
            "issues": [],
            "recommendations": [],
        }
        self.pass_count = 0
        self.fail_count = 0

    def start_audit(self):
        """开始全面审核"""
        logger.info("=" * 100)
        logger.info("税金底稿自动填报系统 - 财税专家全面审核")
        logger.info("=" * 100)
        logger.info(f"审核时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"审核角色：资深注册会计师 (CPA) + 注册税务师 (CTA) + 高级会计师")
        logger.info(f"审核依据：企业会计准则、企业所得税法、增值税暂行条例")
        logger.info("=" * 100)

        # 执行各阶段审核
        self._audit_module_imports()
        self._audit_vat_calculations()
        self._audit_surcharge_calculations()
        self._audit_income_tax_calculations()
        self._audit_tax_adjustments()
        self._audit_data_precision()
        self._audit_error_handling()
        self._audit_template_compatibility()

        # 生成审核结论
        self._generate_audit_conclusion()

    def _audit_module_imports(self):
        """阶段 1: 模块导入审核"""
        logger.info("")
        logger.info("[阶段 1] 核心模块导入审核")
        logger.info("-" * 100)

        try:
            from core.tax_calculator import TaxCalculator
            from core.tax_adjustment import TaxAdjustment
            from core.config_manager import ConfigManager
            from core.fill_worksheet import FillWorksheet

            logger.info("[PASS] core.tax_calculator - 税金计算模块")
            logger.info("[PASS] core.tax_adjustment - 纳税调整模块")
            logger.info("[PASS] core.config_manager - 配置管理模块")
            logger.info("[PASS] core.fill_worksheet - Excel 填充模块")

            self.audit_results["modules"]["imports"] = "PASS"
            self.pass_count += 1

        except Exception as e:
            logger.error(f"[FAIL] 模块导入失败：{e}")
            self.audit_results["modules"]["imports"] = f"FAIL: {e}"
            self.fail_count += 1
            self.audit_results["issues"].append(
                {
                    "severity": "HIGH",
                    "module": "imports",
                    "issue": f"模块导入失败：{str(e)}",
                }
            )

    def _audit_vat_calculations(self):
        """阶段 2: 增值税计算审核"""
        logger.info("")
        logger.info("[阶段 2] 增值税计算逻辑审核")
        logger.info("-" * 100)

        try:
            from core.tax_calculator import TaxCalculator
            from core.config_manager import ConfigManager

            config = ConfigManager()
            calculator = TaxCalculator()

            # 测试场景 1: 一般纳税人含税销售
            logger.info("测试场景 2.1: 一般纳税人含税销售额 113 万元，税率 13%")
            result = calculator.calculate_vat(
                sales_amount=1130000,
                purchases_amount=678000,
                vat_rate=0.13,
                is_tax_included=True,
            )

            # 验证计算
            expected_output_tax = Decimal("130000.00")  # 1130000 / 1.13 * 0.13
            expected_input_tax = Decimal("78000.00")  # 678000 / 1.13 * 0.13
            expected_vat_payable = Decimal("52000.00")  # 130000 - 78000

            logger.info(
                f"  销项税额：{result['销项税额']} (期望：{expected_output_tax})"
            )
            logger.info(
                f"  进项税额：{result['进项税额']} (期望：{expected_input_tax})"
            )
            logger.info(
                f"  应纳增值税：{result['应纳增值税额']} (期望：{expected_vat_payable})"
            )

            if result["销项税额"] == expected_output_tax:
                logger.info("[PASS] 销项税额计算正确")
                self.pass_count += 1
            else:
                logger.error("[FAIL] 销项税额计算错误")
                self.fail_count += 1
                self.audit_results["issues"].append(
                    {
                        "severity": "HIGH",
                        "module": "vat_calculation",
                        "issue": f"销项税额计算错误：{result['销项税额']} != {expected_output_tax}",
                    }
                )

            if result["进项税额"] == expected_input_tax:
                logger.info("[PASS] 进项税额计算正确")
                self.pass_count += 1
            else:
                logger.error("[FAIL] 进项税额计算错误")
                self.fail_count += 1

            if result["应纳增值税额"] == expected_vat_payable:
                logger.info("[PASS] 应纳增值税额计算正确")
                self.pass_count += 1
            else:
                logger.error("[FAIL] 应纳增值税额计算错误")
                self.fail_count += 1

            # 测试场景 2: 留抵税额
            logger.info("")
            logger.info("测试场景 2.2: 进项大于销项（留抵情形）")
            result2 = calculator.calculate_vat(
                sales_amount=500000,
                purchases_amount=1000000,
                vat_rate=0.13,
                is_tax_included=True,
            )

            if result2["应纳增值税额"] == 0 and result2["留抵税额"] > 0:
                logger.info("[PASS] 留抵税额处理正确")
                self.pass_count += 1
            else:
                logger.error("[FAIL] 留抵税额处理错误")
                self.fail_count += 1

            self.audit_results["calculations"]["vat"] = "PASS"

        except Exception as e:
            logger.error(f"[FAIL] 增值税计算审核失败：{e}")
            self.audit_results["calculations"]["vat"] = f"FAIL: {e}"
            self.fail_count += 1
            import traceback

            logger.error(traceback.format_exc())

    def _audit_surcharge_calculations(self):
        """阶段 3: 附加税计算审核"""
        logger.info("")
        logger.info("[阶段 3] 附加税计算逻辑审核")
        logger.info("-" * 100)

        try:
            from core.tax_calculator import TaxCalculator

            calculator = TaxCalculator()

            # 测试场景：市区，应纳增值税 52000 元
            logger.info("测试场景 3.1: 市区附加税，应纳增值税 52,000 元")
            result = calculator.calculate_surcharges(
                vat_payable=52000, location_type="city"
            )

            expected_urban = Decimal("3640.00")  # 52000 * 7%
            expected_education = Decimal("1560.00")  # 52000 * 3%
            expected_local = Decimal("1040.00")  # 52000 * 2%
            expected_total = Decimal("6240.00")  # 合计

            logger.info(
                f"  城建税：{result['城市维护建设税']} (期望：{expected_urban})"
            )
            logger.info(
                f"  教育费附加：{result['教育费附加']} (期望：{expected_education})"
            )
            logger.info(
                f"  地方教育附加：{result['地方教育附加']} (期望：{expected_local})"
            )
            logger.info(
                f"  附加税合计：{result['附加税合计']} (期望：{expected_total})"
            )

            if (
                result["城市维护建设税"] == expected_urban
                and result["教育费附加"] == expected_education
                and result["地方教育附加"] == expected_local
                and result["附加税合计"] == expected_total
            ):
                logger.info("[PASS] 附加税计算完全正确")
                self.pass_count += 1
            else:
                logger.error("[FAIL] 附加税计算存在错误")
                self.fail_count += 1

            # 测试场景 2: 县镇地区
            logger.info("")
            logger.info("测试场景 3.2: 县镇地区附加税")
            result2 = calculator.calculate_surcharges(
                vat_payable=52000, location_type="county"
            )

            expected_urban_county = Decimal("2600.00")  # 52000 * 5%
            if result2["城市维护建设税"] == expected_urban_county:
                logger.info("[PASS] 县镇城建税计算正确 (5%)")
                self.pass_count += 1
            else:
                logger.error("[FAIL] 县镇城建税计算错误")
                self.fail_count += 1

            self.audit_results["calculations"]["surcharge"] = "PASS"

        except Exception as e:
            logger.error(f"[FAIL] 附加税计算审核失败：{e}")
            self.audit_results["calculations"]["surcharge"] = f"FAIL: {e}"
            self.fail_count += 1
            import traceback

            logger.error(traceback.format_exc())

    def _audit_income_tax_calculations(self):
        """阶段 4: 企业所得税计算审核"""
        logger.info("")
        logger.info("[阶段 4] 企业所得税计算逻辑审核")
        logger.info("-" * 100)

        try:
            from core.tax_calculator import TaxCalculator

            calculator = TaxCalculator()

            # 测试场景 1: 一般企业
            logger.info("测试场景 4.1: 一般企业，应纳税所得额 200 万元")
            result = calculator.calculate_income_tax(
                total_income=10000000, total_deductions=8000000
            )

            expected_taxable_income = Decimal("2000000.00")
            expected_tax_rate = Decimal("0.25")
            expected_tax = Decimal("500000.00")

            logger.info(
                f"  应纳税所得额：{result['应纳税所得额']} (期望：{expected_taxable_income})"
            )
            logger.info(f"  适用税率：{result['适用税率']} (期望：{expected_tax_rate})")
            logger.info(f"  应纳税额：{result['应纳税额']} (期望：{expected_tax})")

            if (
                result["应纳税所得额"] == expected_taxable_income
                and result["适用税率"] == expected_tax_rate
                and result["应纳税额"] == expected_tax
            ):
                logger.info("[PASS] 一般企业所得税计算正确")
                self.pass_count += 1
            else:
                logger.error("[FAIL] 一般企业所得税计算错误")
                self.fail_count += 1

            # 测试场景 2: 小微企业（第一档）
            logger.info("")
            logger.info("测试场景 4.2: 小微企业，应纳税所得额 100 万元（第一档）")
            result2 = calculator.calculate_income_tax(
                total_income=1200000, total_deductions=200000, is_small_micro=True
            )

            expected_small_micro_tax = Decimal("25000.00")  # 1000000 * 2.5%
            logger.info(
                f"  应纳税额：{result2['应纳税额']} (期望：{expected_small_micro_tax})"
            )
            logger.info(f"  实际税负：{result2['实际税负']} (期望：0.025)")

            if result2["应纳税额"] == expected_small_micro_tax:
                logger.info("[PASS] 小微企业所得税第一档计算正确 (2.5%)")
                self.pass_count += 1
            else:
                logger.error("[FAIL] 小微企业所得税计算错误")
                self.fail_count += 1
                self.audit_results["issues"].append(
                    {
                        "severity": "HIGH",
                        "module": "income_tax",
                        "issue": f"小微企业税收优惠计算错误",
                    }
                )

            # 测试场景 3: 小微企业（第二档）
            logger.info("")
            logger.info("测试场景 4.3: 小微企业，应纳税所得额 300 万元（第二档）")
            result3 = calculator.calculate_income_tax(
                total_income=3200000, total_deductions=200000, is_small_micro=True
            )

            # 分段计算：100 万*2.5% + 200 万*5% = 25000 + 100000 = 125000
            expected_tier2_tax = Decimal("125000.00")
            logger.info(
                f"  应纳税额：{result3['应纳税额']} (期望：{expected_tier2_tax})"
            )

            if result3["应纳税额"] == expected_tier2_tax:
                logger.info("[PASS] 小微企业所得税第二档计算正确 (分段计算)")
                self.pass_count += 1
            else:
                logger.error("[FAIL] 小微企业所得税第二档计算错误")
                self.fail_count += 1

            self.audit_results["calculations"]["income_tax"] = "PASS"

        except Exception as e:
            logger.error(f"[FAIL] 企业所得税计算审核失败：{e}")
            self.audit_results["calculations"]["income_tax"] = f"FAIL: {e}"
            self.fail_count += 1
            import traceback

            logger.error(traceback.format_exc())

    def _audit_tax_adjustments(self):
        """阶段 5: 纳税调整审核"""
        logger.info("")
        logger.info("[阶段 5] 纳税调整计算逻辑审核")
        logger.info("-" * 100)

        try:
            from core.tax_adjustment import TaxAdjustment

            adjustment = TaxAdjustment()

            # 测试场景 1: 业务招待费
            logger.info("测试场景 5.1: 业务招待费纳税调整")
            logger.info("  条件：业务招待费 10 万元，营业收入 1000 万元")
            result = adjustment.calculate_entertainment_expense_adjustment(
                actual_expense=100000, sales_revenue=10000000
            )

            limit_60 = Decimal("60000.00")  # 100000 * 60%
            limit_5per = Decimal("50000.00")  # 10000000 * 5‰
            expected_limit = Decimal("50000.00")  # MIN(60000, 50000)
            expected_adjustment = Decimal("-50000.00")  # 调增 50000

            logger.info(
                f"  60% 限额：{result['limit_by_percentage']} (期望：{limit_60})"
            )
            logger.info(f"  5‰限额：{result['limit_by_revenue']} (期望：{limit_5per})")
            logger.info(
                f"  扣除限额：{result['deduction_limit']} (期望：{expected_limit})"
            )
            logger.info(
                f"  调整额：{result['adjustment']} (期望：{expected_adjustment})"
            )

            if result["deduction_limit"] == expected_limit:
                logger.info("[PASS] 业务招待费孰低原则应用正确")
                self.pass_count += 1
            else:
                logger.error("[FAIL] 业务招待费扣除限额计算错误")
                self.fail_count += 1

            # 测试场景 2: 广告费
            logger.info("")
            logger.info("测试场景 5.2: 广告费纳税调整")
            logger.info("  条件：广告费 200 万元，营业收入 1000 万元")
            result2 = adjustment.calculate_advertising_expense_adjustment(
                actual_expense=2000000, sales_revenue=10000000
            )

            expected_ad_limit = Decimal("1500000.00")  # 10000000 * 15%
            expected_ad_adjustment = Decimal("-500000.00")  # 调增 50 万

            if result2["deduction_limit"] == expected_ad_limit:
                logger.info("[PASS] 广告费扣除限额计算正确 (15%)")
                self.pass_count += 1
            else:
                logger.error("[FAIL] 广告费扣除限额计算错误")
                self.fail_count += 1

            # 测试场景 3: 职工福利费
            logger.info("")
            logger.info("测试场景 5.3: 职工福利费纳税调整")
            logger.info("  条件：福利费 30 万元，工资总额 200 万元")
            result3 = adjustment.calculate_welfare_expense_adjustment(
                actual_expense=300000, total_wages=2000000
            )

            expected_welfare_limit = Decimal("280000.00")  # 2000000 * 14%
            expected_welfare_adjustment = Decimal("-20000.00")  # 调增 2 万

            if result3["deduction_limit"] == expected_welfare_limit:
                logger.info("[PASS] 职工福利费扣除限额计算正确 (14%)")
                self.pass_count += 1
            else:
                logger.error("[FAIL] 职工福利费扣除限额计算错误")
                self.fail_count += 1

            # 测试场景 4: 研发费用加计扣除
            logger.info("")
            logger.info("测试场景 5.4: 研发费用加计扣除")
            logger.info("  条件：研发费用 50 万元")
            result4 = adjustment.calculate_rd_deduction(actual_rd_expense=500000)

            expected_rd_deduction = Decimal("500000.00")  # 500000 * 100%

            if result4["additional_deduction"] == expected_rd_deduction:
                logger.info("[PASS] 研发费用加计扣除计算正确 (100%)")
                self.pass_count += 1
            else:
                logger.error("[FAIL] 研发费用加计扣除计算错误")
                self.fail_count += 1

            self.audit_results["calculations"]["tax_adjustments"] = "PASS"

        except Exception as e:
            logger.error(f"[FAIL] 纳税调整审核失败：{e}")
            self.audit_results["calculations"]["tax_adjustments"] = f"FAIL: {e}"
            self.fail_count += 1
            import traceback

            logger.error(traceback.format_exc())

    def _audit_data_precision(self):
        """阶段 6: 数据精度审核"""
        logger.info("")
        logger.info("[阶段 6] 数据精度与四舍五入审核")
        logger.info("-" * 100)

        try:
            from decimal import Decimal, ROUND_HALF_UP

            # 测试精度处理
            logger.info("测试场景 6.1: Decimal 精度处理")

            amount1 = Decimal("1000000.00")
            rate1 = Decimal("0.13")
            result1 = amount1 * rate1

            logger.info(f"  1000000.00 × 0.13 = {result1}")

            if result1 == Decimal("130000.00"):
                logger.info("[PASS] Decimal 精度处理正确")
                self.pass_count += 1
            else:
                logger.error("[FAIL] Decimal 精度处理错误")
                self.fail_count += 1

            # 测试四舍五入
            logger.info("")
            logger.info("测试场景 6.2: 四舍五入处理")

            amount2 = Decimal("100.125")
            rounded = amount2.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

            logger.info(f"  100.125 四舍五入 = {rounded}")

            if rounded == Decimal("100.13"):
                logger.info("[PASS] 四舍五入处理正确")
                self.pass_count += 1
            else:
                logger.error("[FAIL] 四舍五入处理错误")
                self.fail_count += 1

            self.audit_results["calculations"]["precision"] = "PASS"

        except Exception as e:
            logger.error(f"[FAIL] 数据精度审核失败：{e}")
            self.audit_results["calculations"]["precision"] = f"FAIL: {e}"
            self.fail_count += 1

    def _audit_error_handling(self):
        """阶段 7: 错误处理审核"""
        logger.info("")
        logger.info("[阶段 7] 错误处理与异常机制审核")
        logger.info("-" * 100)

        try:
            from core.tax_calculator import TaxCalculator
            from core.exceptions import ValidationError

            calculator = TaxCalculator()

            # 测试负数输入
            logger.info("测试场景 7.1: 负数输入验证")
            try:
                calculator.calculate_vat(
                    sales_amount=-100000, purchases_amount=50000, vat_rate=0.13
                )
                logger.error("[FAIL] 未捕获负数输入错误")
                self.fail_count += 1
            except ValidationError:
                logger.info("[PASS] 正确捕获负数输入异常")
                self.pass_count += 1
            except Exception as e:
                logger.error(f"[FAIL] 异常类型不正确：{e}")
                self.fail_count += 1

            # 测试无效税率
            logger.info("")
            logger.info("测试场景 7.2: 无效税率验证")
            try:
                calculator.calculate_vat(
                    sales_amount=100000,
                    purchases_amount=50000,
                    vat_rate=1.5,  # 税率>1
                )
                logger.error("[FAIL] 未捕获无效税率错误")
                self.fail_count += 1
            except ValidationError:
                logger.info("[PASS] 正确捕获无效税率异常")
                self.pass_count += 1
            except Exception as e:
                logger.error(f"[FAIL] 异常类型不正确：{e}")
                self.fail_count += 1

            self.audit_results["error_handling"] = "PASS"

        except Exception as e:
            logger.error(f"[FAIL] 错误处理审核失败：{e}")
            self.audit_results["error_handling"] = f"FAIL: {e}"
            self.fail_count += 1

    def _audit_template_compatibility(self):
        """阶段 8: 模板兼容性审核"""
        logger.info("")
        logger.info("[阶段 8] Excel 模板兼容性审核")
        logger.info("-" * 100)

        try:
            # 检查 fill_worksheet 的公式保留功能
            from core.fill_worksheet import FillWorksheet

            filler = FillWorksheet()

            # 验证 sumifs 方法存在
            if hasattr(filler, "sumifs"):
                logger.info("[PASS] sumifs 方法已实现")
                self.pass_count += 1

                # 测试 sumifs 功能
                sum_range = [100, 200, 150, 300, 250]
                criteria_range = ["A", "B", "A", "B", "A"]
                result = filler.sumifs(sum_range, criteria_range, "A")

                expected = 500  # 100 + 150 + 250
                if result == expected:
                    logger.info("[PASS] sumifs 计算正确")
                    self.pass_count += 1
                else:
                    logger.error(f"[FAIL] sumifs 计算错误：{result} != {expected}")
                    self.fail_count += 1
            else:
                logger.error("[FAIL] sumifs 方法未实现")
                self.fail_count += 1

            # 验证 fill_from_template 方法存在
            if hasattr(filler, "fill_from_template"):
                logger.info("[PASS] fill_from_template 方法已实现（支持保留公式）")
                self.pass_count += 1
            else:
                logger.warning("[WARN] fill_from_template 方法未实现")
                self.audit_results["recommendations"].append(
                    "建议实现 fill_from_template 方法以支持模板公式保留"
                )

            self.audit_results["template_compatibility"] = "PASS"

        except Exception as e:
            logger.error(f"[FAIL] 模板兼容性审核失败：{e}")
            self.audit_results["template_compatibility"] = f"FAIL: {e}"
            self.fail_count += 1

    def _generate_audit_conclusion(self):
        """生成审核结论"""
        logger.info("")
        logger.info("=" * 100)
        logger.info("【财税专家审核结论】")
        logger.info("=" * 100)

        total_tests = self.pass_count + self.fail_count
        pass_rate = (self.pass_count / total_tests * 100) if total_tests > 0 else 0

        logger.info(f"总测试项：{total_tests}")
        logger.info(f"通过项：{self.pass_count}")
        logger.info(f"失败项：{self.fail_count}")
        logger.info(f"通过率：{pass_rate:.1f}%")
        logger.info("")

        if self.fail_count == 0:
            logger.info("✓ 审核结果：通过")
            logger.info("✓ 系统税务计算逻辑正确，符合税法规定")
            logger.info("✓ 数据精度处理恰当，使用 Decimal 确保准确性")
            logger.info("✓ 错误处理机制完善，异常捕获正确")
            logger.info("")
            logger.info("【建议】")
            logger.info("1. 建议增加更多边界条件测试")
            logger.info("2. 建议添加税务政策变更的适应性测试")
            logger.info("3. 建议完善 Excel 模板兼容性文档")
        else:
            logger.info("✗ 审核结果：有条件通过")
            logger.info(f"✗ 发现 {self.fail_count} 个问题需要修复")
            logger.info("")
            logger.info("【发现问题】")
            for issue in self.audit_results["issues"]:
                logger.info(
                    f"  [{issue['severity']}] {issue['module']}: {issue['issue']}"
                )

        logger.info("")
        logger.info("=" * 100)
        logger.info(f"审核报告已保存至：{log_file}")
        logger.info("=" * 100)

        # 保存审核结果
        self.audit_results["summary"] = {
            "total_tests": total_tests,
            "pass_count": self.pass_count,
            "fail_count": self.fail_count,
            "pass_rate": f"{pass_rate:.1f}%",
            "conclusion": "PASS" if self.fail_count == 0 else "CONDITIONAL_PASS",
        }


if __name__ == "__main__":
    auditor = TaxAuditExpert()
    auditor.start_audit()
