# SALT Torpedo and Charitable Giving Incentives

This analysis explores how the SALT (State and Local Tax) deduction cap phase-out—nicknamed the "SALT torpedo"—creates counterintuitive effects on charitable giving incentives.

## Key Finding

Under the One Big Beautiful Bill Act (OBBBA), the SALT deduction cap was raised from $10,000 to $40,000 for 2025. However, this higher cap phases out for high earners:

- **Below $500k income**: Full $40,000 SALT cap
- **$500k - $600k income**: Cap phases out at 30% per $10k of excess income
- **Above $600k income**: Cap floors at $10,000

This creates a surprising result: **a $700k earner gets less tax benefit from a $10k donation than a $300k earner**.

| Income | Tax Savings from $10k Donation | Net Cost |
|--------|-------------------------------|----------|
| $300k | ~$3,500 (35% rate) | ~$6,500 |
| $700k | ~$1,570 (16% rate) | ~$8,430 |

The $700k earner pays **$1,930 more** for the same $10,000 donation!

## Why This Happens

1. **$300k earner**: SALT cap is high enough that they already itemize. The full $10k donation adds to their itemized deductions.

2. **$700k earner**: SALT cap is phased down to $10k, making the standard deduction ($15,750) better than itemizing. When they donate $10k, they switch to itemizing, but only gain $4,250 in extra deductions ($10k SALT + $10k donation = $20k vs $15,750 standard).

## Interactive Charts

View the analysis at: https://policyengine.github.io/salt-torpedo-giving/

- [SALT Cap by Income](https://policyengine.github.io/salt-torpedo-giving/salt_cap.html)
- [Net Cost of $10k Donation](https://policyengine.github.io/salt-torpedo-giving/net_cost.html)
- [Tax Savings by Income](https://policyengine.github.io/salt-torpedo-giving/giving_benefit.html)
- [Effective Giving Incentive Rate](https://policyengine.github.io/salt-torpedo-giving/effective_rate.html)

## Running the Analysis

```bash
# Install dependencies
pip install -e .

# Run analysis and generate charts
python analysis.py
```

Charts are saved to `docs/` for GitHub Pages deployment.

## Data

Generated CSV files are in `data/`:
- `salt_cap_by_income.csv` - SALT deduction cap at each income level
- `donation_benefit_by_income.csv` - Tax savings from $10k donation at each income level

## License

MIT License - PolicyEngine
