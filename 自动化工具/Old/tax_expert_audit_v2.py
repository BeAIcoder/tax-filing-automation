#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
财税专家全面审核脚本 v2
新增：印花税、残保金审核
"""

import sys
import logging
from datetime import datetime
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "自动化工具"))

log_file = f"财税专家审核报告_v2_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[logging.FileHandler(log_file, encoding="utf-8"), logging.StreamHandler()],
)

logger = logging.getLogger("TaxExpertAudit_v2")


class TaxAuditExpertV2:
    """财税审计专家 v2 - 包含印花税和残保金"""

    def __init__(self):
        self.pass_count = 0
        self.fail_count = 0

    def start_audit(self):
        """开始全面审核"""
        logger.info("=" * 100)
        logger.info("税金底稿自动填报系统 - 财税专家全面审核 (v2)")
        logger.info("新增：印花税、残疾人就业保障金审核")
        logger.info("=" * 100)

        # 执行审核
        self._audit_stamp_duty()
        self._audit_disabled_persons_guarantee()

        # 生成结论
        self._generate_conclusion()

    def _audit_stamp_duty(self):
        """印花税计算审核"""
        logger.info("")
        logger.info("[阶段 8] 印花税计算逻辑审核")
        logger.info("-" * 100)

        try:
            from core.tax_calculator import TaxCalculator

            calculator = TaxCalculator()

            # 测试场景 1: 购销合同
            logger.info("测试场景 8.1: 购销合同，金额 100 万元，税率 0.03%")
            result = calculator.calculate_stamp_duty(
                contract_type="purchase_sale", contract_amount=1000000
            )

            expected = Decimal("300.00")
            logger.info(f"  印花税额：{result['stamp_duty']} 元 (期望：{expected})")

            if result["stamp_duty"] == expected:
                logger.info("[PASS] 购销合同印花税计算正确")
                self.pass_count += 1
            else:
                logger.error("[FAIL] 购销合同印花税计算错误")
                self.fail_count += 1

            # 测试场景 2: 加工承揽合同
            logger.info("")
            logger.info("测试场景 8.2: 加工承揽合同，金额 100 万元，税率 0.05%")
            result2 = calculator.calculate_stamp_duty(
                contract_type="processing", contract_amount=1000000
            )

            expected2 = Decimal("500.00")
            if result2["stamp_duty"] == expected2:
                logger.info("[PASS] 加工承揽合同印花税计算正确")
                self.pass_count += 1
            else:
                logger.error("[FAIL] 加工承揽合同印花税计算错误")
                self.fail_count += 1

            # 测试场景 3: 财产租赁合同
            logger.info("")
            logger.info("测试场景 8.3: 财产租赁合同，金额 100 万元，税率 0.1%")
            result3 = calculator.calculate_stamp_duty(
                contract_type="lease", contract_amount=1000000
            )

            expected3 = Decimal("1000.00")
            if result3["stamp_duty"] == expected3:
                logger.info("[PASS] 财产租赁合同印花税计算正确")
                self.pass_count += 1
            else:
                logger.error("[FAIL] 财产租赁合同印花税计算错误")
                self.fail_count += 1

            logger.info("")
            logger.info(
                f"[阶段 8 结果] 印花税审核：{self.pass_count}通过，{self.fail_count}失败"
            )

        except Exception as e:
            logger.error(f"[FAIL] 印花税审核失败：{e}")
            self.fail_count += 1
            import traceback

            logger.error(traceback.format_exc())

    def _audit_disabled_persons_guarantee(self):
        """残保金计算审核"""
        logger.info("")
        logger.info("[阶段 9] 残疾人就业保障金计算审核")
        logger.info("-" * 100)

        try:
            from core.tax_calculator import TaxCalculator

            calculator = TaxCalculator()

            # 测试场景 1: 未达标企业
            logger.info(
                "测试场景 9.1: 企业 100 人，安排残疾人 1 人，年平均工资 10 万元"
            )
            result = calculator.calculate_disabled_persons_guarantee(
                previous_year_employees=100,
                actual_disabled_employees=1,
                previous_year_average_wage=100000,
            )

            # 应安排：100 * 1.5% = 1.5 人
            # 差额：1.5 - 1 = 0.5 人
            # 残保金：0.5 * 100000 = 50000 元
            expected = Decimal("50000.00")

            logger.info(f"  应安排残疾人：{result['required_disabled']:.2f}人")
            logger.info(f"  实际安排：{result['actual_disabled_employees']}人")
            logger.info(f"  差额：{result['shortfall']:.2f}人")
            logger.info(f"  残保金：{result['guarantee_fund']} 元 (期望：{expected})")

            if result["guarantee_fund"] == expected:
                logger.info("[PASS] 残保金计算正确")
                self.pass_count += 1
            else:
                logger.error("[FAIL] 残保金计算错误")
                self.fail_count += 1

            # 测试场景 2: 已达标企业
            logger.info("")
            logger.info("测试场景 9.2: 企业 100 人，安排残疾人 2 人（已达标）")
            result2 = calculator.calculate_disabled_persons_guarantee(
                previous_year_employees=100,
                actual_disabled_employees=2,
                previous_year_average_wage=100000,
            )

            if result2["guarantee_fund"] == 0:
                logger.info("[PASS] 已达标企业免征残保金")
                self.pass_count += 1
            else:
                logger.error("[FAIL] 已达标企业残保金处理错误")
                self.fail_count += 1

            # 测试场景 3: 小微企业
            logger.info("")
            logger.info("测试场景 9.3: 小微企业 20 人，未安排残疾人（30 人以下免征）")
            result3 = calculator.calculate_disabled_persons_guarantee(
                previous_year_employees=20,
                actual_disabled_employees=0,
                previous_year_average_wage=100000,
            )

            if result3["guarantee_fund"] == 0:
                logger.info("[PASS] 小微企业免征残保金")
                self.pass_count += 1
            else:
                logger.error("[FAIL] 小微企业残保金优惠政策未执行")
                self.fail_count += 1

            logger.info("")
            logger.info(
                f"[阶段 9 结果] 残保金审核：{self.pass_count}通过，{self.fail_count}失败"
            )

        except Exception as e:
            logger.error(f"[FAIL] 残保金审核失败：{e}")
            self.fail_count += 1
            import traceback

            logger.error(traceback.format_exc())

    def _generate_conclusion(self):
        """生成审核结论"""
        logger.info("")
        logger.info("=" * 100)
        logger.info("【财税专家审核结论 - v2】")
        logger.info("=" * 100)

        total = self.pass_count + self.fail_count
        rate = (self.pass_count / total * 100) if total > 0 else 0

        logger.info(f"新增测试项：{total}")
        logger.info(f"通过项：{self.pass_count}")
        logger.info(f"失败项：{self.fail_count}")
        logger.info(f"通过率：{rate:.1f}%")
        logger.info("")

        if self.fail_count == 0:
            logger.info("✓ 审核结果：通过")
            logger.info("✓ 印花税计算正确，符合印花税法规定")
            logger.info("✓ 残保金计算正确，符合残疾人就业保障金征收使用管理办法")
            logger.info("")
            logger.info("【建议】")
            logger.info("1. 建议增加更多合同类型的印花税测试")
            logger.info("2. 建议残保金地方优惠政策配置化")
        else:
            logger.info(f"✗ 审核结果：{self.fail_count} 个问题需要修复")

        logger.info("")
        logger.info("=" * 100)
        logger.info(f"审核报告已保存至：{log_file}")
        logger.info("=" * 100)


if __name__ == "__main__":
    auditor = TaxAuditExpertV2()
    auditor.start_audit()
