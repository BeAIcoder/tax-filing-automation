ADJUSTMENT_KEY_MAPPING = {
    "业务招待费": "entertainment_expense",
    "广告费": "advertising_expense",
    "职工福利费": "welfare_expense",
    "工会经费": "union_expense",
    "职工教育经费": "education_expense",
    "捐赠支出": "donation_expense",
    "研发费用加计扣除": "rd_deduction",
}

TAX_OVERRIDE_PATHS = {
    "增值税（一般纳税人）": ("tax_rates", "vat", "rates", "general"),
    "增值税（小规模纳税人）": ("tax_rates", "vat", "rates", "simplified"),
    "企业所得税（一般企业）": ("tax_rates", "income_tax", "rates", "standard"),
    "企业所得税（小微≤100万）": ("tax_rates", "income_tax", "rates", "small_micro", "tier1", "rate"),
    "企业所得税（小微100-300万）": ("tax_rates", "income_tax", "rates", "small_micro", "tier2", "rate"),
    "城市维护建设税（市区）": ("tax_rates", "surcharges", "rates", "urban_construction", "city"),
    "城市维护建设税（县镇）": ("tax_rates", "surcharges", "rates", "urban_construction", "county"),
    "城市维护建设税（其他）": ("tax_rates", "surcharges", "rates", "urban_construction", "town"),
    "教育费附加": ("tax_rates", "surcharges", "rates", "education_surcharge"),
    "地方教育附加": ("tax_rates", "surcharges", "rates", "local_education_surcharge"),
    "业务招待费扣除比例 1": ("deduction_limits", "limits", "entertainment_expense", "rate1"),
    "业务招待费扣除比例 2": ("deduction_limits", "limits", "entertainment_expense", "rate2"),
    "广告费扣除比例": ("deduction_limits", "limits", "advertising_expense", "rate"),
    "职工福利费扣除比例": ("deduction_limits", "limits", "welfare_expense", "rate"),
    "工会经费扣除比例": ("deduction_limits", "limits", "union_expense", "rate"),
    "职工教育经费扣除比例": ("deduction_limits", "limits", "education_expense", "rate"),
    "捐赠支出扣除比例": ("deduction_limits", "limits", "donation_expense", "rate"),
    "研发费用加计扣除": ("deduction_limits", "limits", "rd_deduction", "rate"),
    "印花税 - 购销合同": ("tax_rates", "stamp_duty", "rates", "purchase_sale"),
    "印花税 - 加工承揽合同": ("tax_rates", "stamp_duty", "rates", "processing"),
    "印花税 - 建设工程合同": ("tax_rates", "stamp_duty", "rates", "construction"),
    "印花税 - 财产租赁合同": ("tax_rates", "stamp_duty", "rates", "lease"),
    "印花税 - 借款合同": ("tax_rates", "stamp_duty", "rates", "loan"),
}

REGION_LOCATION_MAPPING = {
    "市区": "city",
    "县镇": "county",
    "其他": "town",
}
