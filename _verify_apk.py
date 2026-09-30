import sys
from pathlib import Path

repo_root = str(Path(__file__).parent)
apk_dir = str(Path(__file__).parent / "APK")
sys.path.insert(0, apk_dir)
sys.path.insert(0, repo_root)

from tax_core.config.manager import ConfigManager
from tax_core.calculators.tax_calculator import TaxCalculator
from tax_core.calculators.tax_adjustment import TaxAdjustment
from tax_core.io.excel_cleaner import ExcelCleaner
from tax_core.io.fill_worksheet import FillWorksheet
from tax_core.models import FinancialData
print("APK tax_core imports: OK")

import importlib
spec = importlib.util.spec_from_file_location("workflow", str(Path(__file__).parent / "APK" / "workflow.py"))
wf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wf)
print("APK workflow module loaded: OK")
print(f"  run_tax_workflow: {hasattr(wf, 'run_tax_workflow')}")
print(f"  calculate_taxes: {hasattr(wf, 'calculate_taxes')}")
print(f"  get_android_output_dir: {hasattr(wf, 'get_android_output_dir')}")
print(f"  FinancialData used: {wf.FinancialData is FinancialData}")

cm = ConfigManager()
tc = TaxCalculator(config_manager=cm)
tax_result = tc.calculate_vat(sales_amount=100000, purchases_amount=60000, vat_rate=0.13, rate_type="general")
print(f"  TaxCalculator functional test: vat_payable={tax_result.get('应纳增值税额', 'N/A')}")

print("\nALL APK IMPORT CHECKS PASSED")
