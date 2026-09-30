from tax_core.calculators.tax_calculator import TaxCalculator
from tax_core.calculators.tax_adjustment import TaxAdjustment
from tax_core.calculators.enterprise_income_tax import (
    TaxpayerTypeInspector,
    EnterpriseIncomeTaxCalculator,
)
from tax_core.calculators.disabled_persons_guarantee import DisabledPersonsGuarantee
from tax_core.calculators.loss_carryforward import LossCarryforwardCalculator
from tax_core.calculators.fixed_asset_rd import (
    FixedAssetDepreciationCalculator,
    RDSuperDeductionCalculator,
    DisabledEmployeeSuperDeductionCalculator,
)
