from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Dict, List, Optional


@dataclass
class ExpenseItem:
    amount: float = 0.0
    carryover: float = 0.0


@dataclass
class FinancialData:
    revenue: float = 0.0
    total_wages: float = 0.0
    accounting_profit: float = 0.0
    total_income: float = 0.0
    total_expenses: float = 0.0

    sales_amount: float = 0.0
    purchases_amount: float = 0.0

    output_tax: Optional[float] = None
    input_tax: Optional[float] = None
    input_tax_transfer: float = 0.0
    carryforward_input_tax: float = 0.0
    vat_payable: Optional[float] = None
    vat_rate: Optional[float] = None
    rate_type: str = "general"
    is_tax_included: bool = True

    entertainment_expense: ExpenseItem = field(default_factory=lambda: ExpenseItem())
    advertising_expense: ExpenseItem = field(default_factory=lambda: ExpenseItem())
    welfare_expense: ExpenseItem = field(default_factory=lambda: ExpenseItem())
    union_expense: ExpenseItem = field(default_factory=lambda: ExpenseItem())
    education_expense: ExpenseItem = field(default_factory=lambda: ExpenseItem())
    donation_expense: ExpenseItem = field(default_factory=lambda: ExpenseItem())
    rd_expense: ExpenseItem = field(default_factory=lambda: ExpenseItem())

    company_type: str = "一般企业"
    region: str = "市区"
    is_small_micro: bool = False
    is_high_tech: bool = False
    location_type: str = "city"

    previous_carry_forwards: Dict[str, float] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {
            "revenue": self.revenue,
            "total_wages": self.total_wages,
            "accounting_profit": self.accounting_profit,
            "income": {"total": self.total_income},
            "expenses": {"total": self.total_expenses},
            "sales": {"amount": self.sales_amount},
            "purchases": {"amount": self.purchases_amount},
            "entertainment_expense": {"amount": self.entertainment_expense.amount},
            "advertising_expense": {"amount": self.advertising_expense.amount, "carryover": self.advertising_expense.carryover},
            "welfare_expense": {"amount": self.welfare_expense.amount},
            "union_expense": {"amount": self.union_expense.amount},
            "education_expense": {"amount": self.education_expense.amount, "carryover": self.education_expense.carryover},
            "donation_expense": {"amount": self.donation_expense.amount, "carryover": self.donation_expense.carryover},
            "rd_expense": {"amount": self.rd_expense.amount},
            "company_type": self.company_type,
            "region": self.region,
            "is_small_micro": self.is_small_micro,
            "is_high_tech": self.is_high_tech,
            "location_type": self.location_type,
            "previous_carry_forwards": self.previous_carry_forwards,
        }
        if self.output_tax is not None:
            d["output_tax"] = self.output_tax
        if self.input_tax is not None:
            d["input_tax"] = self.input_tax
        if self.input_tax_transfer:
            d["input_tax_transfer"] = self.input_tax_transfer
        if self.carryforward_input_tax:
            d["carryforward_input_tax"] = self.carryforward_input_tax
        if self.vat_payable is not None:
            d["vat_payable"] = self.vat_payable
        if self.vat_rate is not None:
            d["vat_rate"] = self.vat_rate
        d["rate_type"] = self.rate_type
        d["is_tax_included"] = self.is_tax_included
        d.update(self.extra)
        return d

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "FinancialData":
        def _exp(key: str) -> ExpenseItem:
            item = data.get(key, {})
            if isinstance(item, dict):
                return ExpenseItem(amount=item.get("amount", 0.0), carryover=item.get("carryover", 0.0))
            return ExpenseItem(amount=float(item) if item else 0.0)

        return cls(
            revenue=data.get("revenue", 0.0),
            total_wages=data.get("total_wages", 0.0),
            accounting_profit=data.get("accounting_profit", 0.0),
            total_income=data.get("income", {}).get("total", data.get("total_income", 0.0)),
            total_expenses=data.get("expenses", {}).get("total", data.get("total_expenses", 0.0)),
            sales_amount=data.get("sales", {}).get("amount", data.get("sales_amount", 0.0)),
            purchases_amount=data.get("purchases", {}).get("amount", data.get("purchases_amount", 0.0)),
            output_tax=data.get("output_tax"),
            input_tax=data.get("input_tax"),
            input_tax_transfer=data.get("input_tax_transfer", 0.0),
            carryforward_input_tax=data.get("carryforward_input_tax", 0.0),
            vat_payable=data.get("vat_payable"),
            vat_rate=data.get("vat_rate"),
            rate_type=data.get("rate_type", "general"),
            is_tax_included=data.get("is_tax_included", True),
            entertainment_expense=_exp("entertainment_expense"),
            advertising_expense=_exp("advertising_expense"),
            welfare_expense=_exp("welfare_expense"),
            union_expense=_exp("union_expense"),
            education_expense=_exp("education_expense"),
            donation_expense=_exp("donation_expense"),
            rd_expense=_exp("rd_expense"),
            company_type=data.get("company_type", "一般企业"),
            region=data.get("region", "市区"),
            is_small_micro=data.get("is_small_micro", False),
            is_high_tech=data.get("is_high_tech", False),
            location_type=data.get("location_type", "city"),
            previous_carry_forwards=data.get("previous_carry_forwards", {}),
            extra={k: v for k, v in data.items() if k not in {
                "revenue", "total_wages", "accounting_profit", "income", "expenses",
                "sales", "purchases", "output_tax", "input_tax", "input_tax_transfer",
                "carryforward_input_tax", "vat_payable", "vat_rate", "rate_type",
                "is_tax_included", "entertainment_expense", "advertising_expense",
                "welfare_expense", "union_expense", "education_expense",
                "donation_expense", "rd_expense", "company_type", "region",
                "is_small_micro", "is_high_tech", "location_type",
                "previous_carry_forwards", "total_income", "total_expenses",
                "sales_amount", "purchases_amount",
            }},
        )


@dataclass
class TaxSummary:
    vat: Decimal = Decimal("0.00")
    surcharge: Decimal = Decimal("0.00")
    income_tax: Decimal = Decimal("0.00")
    stamp_duty: Decimal = Decimal("0.00")
    dpf: Decimal = Decimal("0.00")

    @property
    def total(self) -> Decimal:
        return self.vat + self.surcharge + self.income_tax + self.stamp_duty + self.dpf
