import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

print("=== 1. tax_core top-level ===")
import tax_core
print("  OK: tax_core")

print("=== 2. tax_core.models ===")
from tax_core.models import FinancialData, ExpenseItem, TaxSummary
fd = FinancialData(revenue=1000000, total_wages=500000)
print(f"  OK: FinancialData(revenue={fd.revenue}, total_wages={fd.total_wages})")
d = fd.to_dict()
print(f"  OK: to_dict() keys={len(d)}")
fd2 = FinancialData.from_dict(d)
print(f"  OK: from_dict() revenue={fd2.revenue}")

print("=== 3. tax_core.exceptions ===")
from tax_core.exceptions import TaxCalculationError, ConfigurationError, ValidationError, FileOperationError, ExcelOperationError
print("  OK: all 5 exceptions")

print("=== 4. tax_core.helpers ===")
from tax_core.helpers import round_money, safe_float, format_number, is_numeric, validate_path, calculate_percentage, open_path
print(f"  OK: round_money(1.235, 2)={round_money(1.235, 2)}")

print("=== 5. tax_core.config ===")
from tax_core.config.manager import ConfigManager
from tax_core.config.validator import verify_config_integrity, compute_config_checksum
cm = ConfigManager()
vat_rate = cm.get_vat_rate("general")
print(f"  OK: ConfigManager() loaded, vat.general={vat_rate}")
ok = verify_config_integrity(str(cm.config_path))
print(f"  OK: verify_config_integrity={ok}")
cs = compute_config_checksum(str(cm.config_path))
print(f"  OK: checksum={cs[:16]}...")

print("=== 6. tax_core.calculators ===")
from tax_core.calculators.tax_calculator import TaxCalculator
from tax_core.calculators.tax_adjustment import TaxAdjustment
from tax_core.calculators.enterprise_income_tax import TaxpayerTypeInspector, EnterpriseIncomeTaxCalculator
from tax_core.calculators.disabled_persons_guarantee import DisabledPersonsGuarantee
from tax_core.calculators.loss_carryforward import LossCarryforwardCalculator, LossType, LossStatus
from tax_core.calculators.fixed_asset_rd import FixedAssetDepreciationCalculator, RDSuperDeductionCalculator, AssetType, AssetStatus
tc = TaxCalculator(config_manager=cm)
vat_result = tc.calculate_vat(sales_amount=100000, purchases_amount=60000, vat_rate=0.13, rate_type="general")
print(f"  OK: TaxCalculator.calculate_vat() vat_payable={vat_result.get('应纳增值税额', vat_result.get('vat_payable'))}")
adv_result = tc.calculate_income_tax_advanced({"taxable_income": 100000}, {"is_small_micro": False})
print(f"  OK: TaxCalculator.calculate_income_tax_advanced()")

print("=== 7. tax_core.io ===")
from tax_core.io.excel_cleaner import ExcelCleaner
from tax_core.io.fill_worksheet import FillWorksheet
print("  OK: ExcelCleaner, FillWorksheet")

print()
print("ALL IMPORT CHECKS PASSED")
