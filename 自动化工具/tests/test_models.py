import pytest
from decimal import Decimal
from pathlib import Path
from tax_core.models import FinancialData, ExpenseItem, TaxSummary


class TestExpenseItem:
    def test_default_values(self):
        item = ExpenseItem()
        assert item.amount == 0.0
        assert item.carryover == 0.0

    def test_custom_values(self):
        item = ExpenseItem(amount=50000.0, carryover=3000.0)
        assert item.amount == 50000.0
        assert item.carryover == 3000.0


class TestTaxSummary:
    def test_default_zero(self):
        s = TaxSummary()
        assert s.total == Decimal("0.00")

    def test_total_calculation(self):
        s = TaxSummary(
            vat=Decimal("10000"),
            surcharge=Decimal("1200"),
            income_tax=Decimal("25000"),
            stamp_duty=Decimal("500"),
            dpf=Decimal("300"),
        )
        assert s.total == Decimal("37000")

    def test_decimal_precision(self):
        s = TaxSummary(vat=Decimal("10000.125"), surcharge=Decimal("200.875"))
        assert s.total == Decimal("10201.000")


class TestFinancialData:
    def test_default_construction(self):
        fd = FinancialData()
        assert fd.revenue == 0.0
        assert fd.total_wages == 0.0
        assert fd.company_type == "一般企业"
        assert fd.is_small_micro is False
        assert fd.is_high_tech is False
        assert fd.location_type == "city"

    def test_custom_construction(self):
        fd = FinancialData(
            revenue=5000000,
            total_wages=2000000,
            accounting_profit=1500000,
            company_type="小微企业",
            is_small_micro=True,
            region="县镇",
            location_type="county",
        )
        assert fd.revenue == 5000000
        assert fd.is_small_micro is True
        assert fd.location_type == "county"

    def test_expense_items(self):
        fd = FinancialData(
            entertainment_expense=ExpenseItem(amount=100000),
            advertising_expense=ExpenseItem(amount=500000, carryover=50000),
        )
        assert fd.entertainment_expense.amount == 100000
        assert fd.advertising_expense.carryover == 50000

    def test_to_dict_basic_fields(self):
        fd = FinancialData(revenue=1000000, total_wages=500000)
        d = fd.to_dict()
        assert d["revenue"] == 1000000
        assert d["total_wages"] == 500000
        assert "income" in d
        assert d["income"]["total"] == 0.0

    def test_to_dict_expense_items(self):
        fd = FinancialData(
            entertainment_expense=ExpenseItem(amount=80000),
            advertising_expense=ExpenseItem(amount=200000, carryover=30000),
        )
        d = fd.to_dict()
        assert d["entertainment_expense"]["amount"] == 80000
        assert d["advertising_expense"]["amount"] == 200000
        assert d["advertising_expense"]["carryover"] == 30000

    def test_to_dict_optional_fields_absent(self):
        fd = FinancialData()
        d = fd.to_dict()
        assert "output_tax" not in d
        assert "input_tax" not in d
        assert "vat_payable" not in d

    def test_to_dict_optional_fields_present(self):
        fd = FinancialData(output_tax=50000, input_tax=30000, vat_payable=20000, vat_rate=0.13)
        d = fd.to_dict()
        assert d["output_tax"] == 50000
        assert d["input_tax"] == 30000
        assert d["vat_payable"] == 20000
        assert d["vat_rate"] == 0.13

    def test_from_dict_basic(self):
        data = {"revenue": 2000000, "total_wages": 800000}
        fd = FinancialData.from_dict(data)
        assert fd.revenue == 2000000
        assert fd.total_wages == 800000

    def test_from_dict_nested_income_expenses(self):
        data = {"income": {"total": 5000000}, "expenses": {"total": 3000000}}
        fd = FinancialData.from_dict(data)
        assert fd.total_income == 5000000
        assert fd.total_expenses == 3000000

    def test_from_dict_nested_sales_purchases(self):
        data = {"sales": {"amount": 4000000}, "purchases": {"amount": 2000000}}
        fd = FinancialData.from_dict(data)
        assert fd.sales_amount == 4000000
        assert fd.purchases_amount == 2000000

    def test_from_dict_expense_items(self):
        data = {
            "entertainment_expense": {"amount": 60000, "carryover": 5000},
            "rd_expense": {"amount": 1000000},
        }
        fd = FinancialData.from_dict(data)
        assert fd.entertainment_expense.amount == 60000
        assert fd.entertainment_expense.carryover == 5000
        assert fd.rd_expense.amount == 1000000

    def test_from_dict_scalar_expense_fallback(self):
        data = {"entertainment_expense": 75000}
        fd = FinancialData.from_dict(data)
        assert fd.entertainment_expense.amount == 75000.0

    def test_from_dict_runtime_context(self):
        data = {"company_type": "小微企业", "region": "县镇"}
        fd = FinancialData.from_dict(data)
        assert fd.company_type == "小微企业"
        assert fd.region == "县镇"

    def test_from_dict_extra_fields_preserved(self):
        data = {"revenue": 100000, "custom_field": "test_value", "another_field": 42}
        fd = FinancialData.from_dict(data)
        assert fd.extra["custom_field"] == "test_value"
        assert fd.extra["another_field"] == 42

    def test_roundtrip_to_dict_from_dict(self):
        fd = FinancialData(
            revenue=5000000,
            total_wages=2000000,
            accounting_profit=1500000,
            total_income=5000000,
            total_expenses=3500000,
            sales_amount=4500000,
            purchases_amount=2500000,
            output_tax=50000,
            input_tax=30000,
            vat_rate=0.13,
            rate_type="general",
            entertainment_expense=ExpenseItem(amount=80000),
            advertising_expense=ExpenseItem(amount=200000, carryover=30000),
            welfare_expense=ExpenseItem(amount=280000),
            union_expense=ExpenseItem(amount=40000),
            education_expense=ExpenseItem(amount=60000, carryover=10000),
            donation_expense=ExpenseItem(amount=50000, carryover=5000),
            rd_expense=ExpenseItem(amount=1000000),
            company_type="小微企业",
            is_small_micro=True,
            region="县镇",
            location_type="county",
            previous_carry_forwards={"2024": 100000},
        )
        d = fd.to_dict()
        fd2 = FinancialData.from_dict(d)
        assert fd2.revenue == fd.revenue
        assert fd2.total_wages == fd.total_wages
        assert fd2.total_income == fd.total_income
        assert fd2.entertainment_expense.amount == fd.entertainment_expense.amount
        assert fd2.advertising_expense.carryover == fd.advertising_expense.carryover
        assert fd2.is_small_micro == fd.is_small_micro
        assert fd2.location_type == fd.location_type
        assert fd2.previous_carry_forwards == fd.previous_carry_forwards

    def test_from_dict_with_none_expense(self):
        data = {"entertainment_expense": None}
        fd = FinancialData.from_dict(data)
        assert fd.entertainment_expense.amount == 0.0

    def test_from_dict_with_missing_keys(self):
        fd = FinancialData.from_dict({})
        assert fd.revenue == 0.0
        assert fd.total_wages == 0.0
        assert fd.company_type == "一般企业"

    def test_to_dict_includes_previous_carry_forwards(self):
        fd = FinancialData(previous_carry_forwards={"2023": 50000, "2024": 30000})
        d = fd.to_dict()
        assert d["previous_carry_forwards"] == {"2023": 50000, "2024": 30000}


class TestFinancialDataWithWorkflow:
    def test_calculate_taxes_accepts_dataclass(self):
        from core.config_manager import ConfigManager
        from workflow import calculate_taxes
        config_path = str(Path(__file__).resolve().parents[1] / "config" / "tax_config.json")
        cm = ConfigManager(config_path)
        fd = FinancialData(
            sales_amount=100000,
            purchases_amount=60000,
            vat_rate=0.13,
            rate_type="general",
            is_tax_included=True,
            total_income=40000,
            total_expenses=20000,
        )
        result = calculate_taxes(fd, cm)
        assert "增值税" in result

    def test_calculate_taxes_dict_still_works(self):
        from core.config_manager import ConfigManager
        from workflow import calculate_taxes
        config_path = str(Path(__file__).resolve().parents[1] / "config" / "tax_config.json")
        cm = ConfigManager(config_path)
        data = {
            "sales": {"amount": 100000},
            "purchases": {"amount": 60000},
            "vat_rate": 0.13,
            "rate_type": "general",
            "is_tax_included": True,
            "income": {"total": 40000},
            "expenses": {"total": 20000},
        }
        result = calculate_taxes(data, cm)
        assert "增值税" in result
