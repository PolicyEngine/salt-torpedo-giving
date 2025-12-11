"""
SALT Torpedo and Charitable Giving Incentives Analysis

This script analyzes how the SALT cap phase-out (the "SALT torpedo")
affects the tax benefit of charitable donations at different income levels.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from policyengine_us import Simulation
import os

# PolicyEngine app-v2 design system colors
TEAL_50 = "#E6FFFA"
TEAL_100 = "#B2F5EA"
TEAL_200 = "#81E6D9"
TEAL_300 = "#4FD1C5"
TEAL_500 = "#319795"  # Primary teal
TEAL_700 = "#285E61"
TEAL_900 = "#1D4044"

GRAY_200 = "#E2E8F0"
GRAY_400 = "#9CA3AF"
GRAY_500 = "#6B7280"
GRAY_700 = "#344054"

ERROR = "#EF4444"
WARNING_BG = "#FEF3C7"
WARNING_TEXT = "#92400E"

# Logo URL
LOGO_URL = "https://raw.githubusercontent.com/PolicyEngine/policyengine-app/master/src/images/logos/policyengine/teal.png"

# Chart styling - Inter font (PolicyEngine's official font)
CHART_FONT = dict(family="Inter, sans-serif", size=14, color="#000000")
CHART_LAYOUT = dict(
    font=CHART_FONT,
    plot_bgcolor="white",
    paper_bgcolor="white",
    hovermode="x unified",
    template="plotly_white",
)


def format_fig(fig: go.Figure) -> go.Figure:
    """Apply PolicyEngine design system to Plotly figure."""
    fig.update_layout(
        font=CHART_FONT,
        plot_bgcolor="white",
        paper_bgcolor="white",
        template="plotly_white",
        margin=dict(l=80, r=80, t=80, b=100),
    )

    # Add PolicyEngine teal logo
    fig.add_layout_image(
        dict(
            source=LOGO_URL,
            xref="paper",
            yref="paper",
            x=1.0,
            y=-0.12,
            sizex=0.12,
            sizey=0.12,
            xanchor="right",
            yanchor="bottom",
        )
    )

    return fig


def create_simulation(income: float, donation: float = 0, state: str = "NY") -> Simulation:
    """Create a PolicyEngine simulation for a single filer."""
    # Convert numpy types to native Python types for JSON serialization
    income = int(income) if hasattr(income, 'item') else int(income)
    donation = float(donation) if hasattr(donation, 'item') else float(donation)

    situation = {
        "people": {
            "you": {
                "age": {"2025": 40},
                "employment_income": {"2025": income},
                "charitable_cash_donations": {"2025": donation},
            }
        },
        "families": {"your family": {"members": ["you"]}},
        "marital_units": {"your marital unit": {"members": ["you"]}},
        "tax_units": {"your tax unit": {"members": ["you"]}},
        "spm_units": {"your spm unit": {"members": ["you"]}},
        "households": {
            "your household": {
                "members": ["you"],
                "state_name": {"2025": state},
            }
        },
    }
    return Simulation(situation=situation)


def calculate_salt_cap(income: float) -> float:
    """Calculate the OBBBA SALT cap for a given income.

    The SALT cap is:
    - $40,000 for income below $500,000
    - Phases out by $3,000 per $10,000 of income above $500,000
    - $10,000 floor for income above ~$600,000
    """
    if income <= 500000:
        return 40000
    elif income >= 600000:
        return 10000
    else:
        # Phase-out: reduce by $3,000 per $10,000 excess
        excess = income - 500000
        reduction = (excess / 10000) * 3000
        return max(10000, 40000 - reduction)


def calculate_salt_cap_by_income(
    incomes: np.ndarray, state: str = "NY"
) -> pd.DataFrame:
    """Calculate the SALT cap at different income levels."""
    results = []
    for income in incomes:
        sim = create_simulation(income, 0, state)
        salt_deduction = sim.calculate("salt_deduction", 2025)[0]
        state_tax = sim.calculate("state_income_tax", 2025)[0]
        uncapped_salt = sim.calculate("state_and_local_sales_or_income_tax", 2025)[0]
        salt_cap = calculate_salt_cap(income)
        results.append({
            "income": income,
            "salt_cap": salt_cap,  # The actual cap (what we want to show)
            "salt_deduction": salt_deduction,  # What's actually claimed
            "state_tax": state_tax,
            "uncapped_salt": uncapped_salt,
        })
    return pd.DataFrame(results)


def calculate_donation_benefit(
    incomes: np.ndarray, donation: float = 10000, state: str = "NY"
) -> pd.DataFrame:
    """Calculate tax savings from a donation at different income levels."""
    results = []
    for income in incomes:
        # Without donation
        sim0 = create_simulation(income, 0, state)
        tax0 = sim0.calculate("income_tax", 2025)[0]
        itemizes0 = sim0.calculate("tax_unit_itemizes", 2025)[0]
        deduction0 = sim0.calculate("taxable_income_deductions", 2025)[0]

        # With donation
        sim1 = create_simulation(income, donation, state)
        tax1 = sim1.calculate("income_tax", 2025)[0]
        itemizes1 = sim1.calculate("tax_unit_itemizes", 2025)[0]
        deduction1 = sim1.calculate("taxable_income_deductions", 2025)[0]

        tax_savings = tax0 - tax1
        effective_rate = (tax_savings / donation) * 100 if donation > 0 else 0
        extra_deduction = deduction1 - deduction0

        results.append({
            "income": income,
            "tax_without_donation": tax0,
            "tax_with_donation": tax1,
            "tax_savings": tax_savings,
            "effective_rate": effective_rate,
            "itemizes_before": itemizes0,
            "itemizes_after": itemizes1,
            "switches_to_itemizing": not itemizes0 and itemizes1,
            "deduction_before": deduction0,
            "deduction_after": deduction1,
            "extra_deduction": extra_deduction,
        })
    return pd.DataFrame(results)


def create_salt_cap_chart(df: pd.DataFrame) -> go.Figure:
    """Create chart showing SALT cap by income."""
    fig = go.Figure()

    # SALT cap line (the actual cap, not what's claimed)
    fig.add_trace(go.Scatter(
        x=df["income"],
        y=df["salt_cap"],
        mode="lines",
        name="SALT Cap",
        line=dict(color=TEAL_500, width=3),
        hovertemplate="Income: $%{x:,.0f}<br>SALT Cap: $%{y:,.0f}<extra></extra>",
    ))

    # Add phase-out region annotation
    fig.add_vrect(
        x0=500000, x1=600000,
        fillcolor=TEAL_300, opacity=0.2,
        line_width=0,
        annotation_text="Phase-out<br>region",
        annotation_position="top",
    )

    # Add horizontal lines for caps
    fig.add_hline(y=40000, line_dash="dash", line_color=GRAY_500,
                  annotation_text="$40k cap", annotation_position="right")
    fig.add_hline(y=10000, line_dash="dash", line_color=GRAY_500,
                  annotation_text="$10k floor", annotation_position="right")

    fig.update_layout(
        **CHART_LAYOUT,
        title=dict(
            text="The SALT Torpedo: Cap Phases Out for High Earners",
            font=dict(size=20),
        ),
        xaxis=dict(
            title="Income",
            tickformat="$,.0f",
            gridcolor=GRAY_200,
            showgrid=True,
        ),
        yaxis=dict(
            title="Maximum SALT Deduction",
            tickformat="$,.0f",
            gridcolor=GRAY_200,
            showgrid=True,
            range=[0, 45000],
        ),
        showlegend=False,
        height=500,
    )

    return format_fig(fig)


def create_giving_benefit_chart(df: pd.DataFrame, donation: float) -> go.Figure:
    """Create chart showing tax savings from donation by income."""
    fig = go.Figure()

    # Tax savings line
    fig.add_trace(go.Scatter(
        x=df["income"],
        y=df["tax_savings"],
        mode="lines",
        name="Tax Savings",
        line=dict(color=TEAL_500, width=3),
        hovertemplate="Income: $%{x:,.0f}<br>Tax Savings: $%{y:,.0f}<extra></extra>",
    ))

    # Highlight the "torpedo" zone where savings drop
    torpedo_mask = df["switches_to_itemizing"]
    if torpedo_mask.any():
        torpedo_df = df[torpedo_mask]
        fig.add_trace(go.Scatter(
            x=torpedo_df["income"],
            y=torpedo_df["tax_savings"],
            mode="markers",
            name="Switches to Itemizing",
            marker=dict(color=TEAL_900, size=8),
            hovertemplate="Income: $%{x:,.0f}<br>Tax Savings: $%{y:,.0f}<br>(Switches to itemizing)<extra></extra>",
        ))

    # Add phase-out region
    fig.add_vrect(
        x0=500000, x1=600000,
        fillcolor=TEAL_300, opacity=0.2,
        line_width=0,
    )

    fig.update_layout(
        **CHART_LAYOUT,
        title=dict(
            text=f"Tax Savings from ${donation:,.0f} Donation by Income",
            font=dict(size=20),
        ),
        xaxis=dict(
            title="Income",
            tickformat="$,.0f",
            gridcolor=GRAY_200,
            showgrid=True,
        ),
        yaxis=dict(
            title="Federal Tax Savings",
            tickformat="$,.0f",
            gridcolor=GRAY_200,
            showgrid=True,
        ),
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
        ),
        height=500,
    )

    return format_fig(fig)


def create_effective_rate_chart(df: pd.DataFrame, donation: float) -> go.Figure:
    """Create chart showing effective giving incentive rate by income."""
    fig = go.Figure()

    # Effective rate line
    fig.add_trace(go.Scatter(
        x=df["income"],
        y=df["effective_rate"],
        mode="lines",
        name="Effective Giving Incentive",
        line=dict(color=TEAL_500, width=3),
        fill="tozeroy",
        fillcolor="rgba(49, 151, 149, 0.1)",
        hovertemplate="Income: $%{x:,.0f}<br>Effective Rate: %{y:.1f}%<extra></extra>",
    ))

    # Add phase-out region
    fig.add_vrect(
        x0=500000, x1=600000,
        fillcolor=TEAL_300, opacity=0.2,
        line_width=0,
        annotation_text="SALT<br>Torpedo",
        annotation_position="top",
    )

    # Reference line for top marginal rate
    fig.add_hline(y=37, line_dash="dash", line_color=GRAY_500,
                  annotation_text="37% top rate", annotation_position="right")

    fig.update_layout(
        **CHART_LAYOUT,
        title=dict(
            text=f"Giving Incentive Rate for ${donation:,.0f} Donation",
            font=dict(size=20),
        ),
        xaxis=dict(
            title="Income",
            tickformat="$,.0f",
            gridcolor=GRAY_200,
            showgrid=True,
        ),
        yaxis=dict(
            title="Tax Savings per $1 Donated (%)",
            ticksuffix="%",
            gridcolor=GRAY_200,
            showgrid=True,
            range=[0, 45],
        ),
        showlegend=False,
        height=500,
    )

    return format_fig(fig)


def create_net_cost_chart(df: pd.DataFrame, donation: float) -> go.Figure:
    """Create chart showing net cost of donation by income."""
    df = df.copy()
    df["net_cost"] = donation - df["tax_savings"]
    df["net_cost_pct"] = (df["net_cost"] / donation) * 100

    fig = go.Figure()

    # Net cost line
    fig.add_trace(go.Scatter(
        x=df["income"],
        y=df["net_cost"],
        mode="lines",
        name="Net Cost of Donation",
        line=dict(color=TEAL_500, width=3),
        fill="tozeroy",
        fillcolor="rgba(49, 151, 149, 0.15)",
        hovertemplate="Income: $%{x:,.0f}<br>Net Cost: $%{y:,.0f}<extra></extra>",
    ))

    # Add phase-out region
    fig.add_vrect(
        x0=500000, x1=600000,
        fillcolor=WARNING_BG, opacity=0.5,
        line_width=0,
        annotation_text="SALT<br>Torpedo",
        annotation_position="top",
        annotation=dict(font=dict(color=WARNING_TEXT)),
    )

    # Reference line for donation amount
    fig.add_hline(y=donation, line_dash="dash", line_color=GRAY_500,
                  annotation_text=f"${donation:,.0f} (no tax benefit)",
                  annotation_position="right")

    # Annotate key points
    # Find min net cost (max benefit)
    min_idx = df["net_cost"].idxmin()
    min_cost = df.loc[min_idx, "net_cost"]
    min_income = df.loc[min_idx, "income"]

    fig.add_annotation(
        x=min_income,
        y=min_cost,
        text=f"Best deal:<br>${min_cost:,.0f} net cost<br>at ${min_income/1000:.0f}k income",
        showarrow=True,
        arrowhead=2,
        arrowcolor=TEAL_900,
        font=dict(size=12),
        ax=-60,
        ay=-40,
    )

    # Find cost at $700k (worst in high income range)
    cost_700k = df[df["income"] == 700000]["net_cost"].values[0]
    fig.add_annotation(
        x=700000,
        y=cost_700k,
        text=f"${cost_700k:,.0f} net cost<br>at $700k income",
        showarrow=True,
        arrowhead=2,
        arrowcolor=TEAL_900,
        font=dict(size=12),
        ax=60,
        ay=-40,
    )

    fig.update_layout(
        **CHART_LAYOUT,
        title=dict(
            text=f"Net Cost of a ${donation:,.0f} Donation (After Tax Savings)",
            font=dict(size=20),
        ),
        xaxis=dict(
            title="Income",
            tickformat="$,.0f",
            gridcolor=GRAY_200,
            showgrid=True,
        ),
        yaxis=dict(
            title="Net Cost After Tax Savings",
            tickformat="$,.0f",
            gridcolor=GRAY_200,
            showgrid=True,
            range=[0, donation * 1.1],
        ),
        showlegend=False,
        height=500,
    )

    return format_fig(fig)


def create_combined_chart(salt_df: pd.DataFrame, benefit_df: pd.DataFrame, donation: float) -> go.Figure:
    """Create a combined chart with SALT cap and giving incentive."""
    fig = make_subplots(
        rows=2, cols=1,
        subplot_titles=(
            "SALT Deduction Cap by Income",
            f"Tax Savings from ${donation:,.0f} Donation"
        ),
        vertical_spacing=0.12,
    )

    # SALT cap
    fig.add_trace(go.Scatter(
        x=salt_df["income"],
        y=salt_df["salt_cap"],
        mode="lines",
        name="SALT Cap",
        line=dict(color=TEAL_500, width=3),
        hovertemplate="Income: $%{x:,.0f}<br>SALT Cap: $%{y:,.0f}<extra></extra>",
    ), row=1, col=1)

    # Tax savings
    fig.add_trace(go.Scatter(
        x=benefit_df["income"],
        y=benefit_df["tax_savings"],
        mode="lines",
        name="Tax Savings",
        line=dict(color=TEAL_900, width=3),
        hovertemplate="Income: $%{x:,.0f}<br>Tax Savings: $%{y:,.0f}<extra></extra>",
    ), row=2, col=1)

    # Add phase-out regions to both
    for row in [1, 2]:
        fig.add_vrect(
            x0=500000, x1=600000,
            fillcolor=TEAL_300, opacity=0.2,
            line_width=0,
            row=row, col=1,
        )

    fig.update_xaxes(tickformat="$,.0f", gridcolor=GRAY_200, row=1, col=1)
    fig.update_xaxes(tickformat="$,.0f", gridcolor=GRAY_200, title="Income", row=2, col=1)
    fig.update_yaxes(tickformat="$,.0f", gridcolor=GRAY_200, title="SALT Cap", row=1, col=1)
    fig.update_yaxes(tickformat="$,.0f", gridcolor=GRAY_200, title="Tax Savings", row=2, col=1)

    fig.update_layout(
        **CHART_LAYOUT,
        title=dict(
            text="How the SALT Torpedo Affects Giving Incentives",
            font=dict(size=22),
        ),
        showlegend=False,
        height=700,
    )

    return format_fig(fig)


def save_chart_html(fig: go.Figure, filename: str, output_dir: str = "docs"):
    """Save a Plotly figure as a standalone HTML file with Inter font loaded."""
    os.makedirs(output_dir, exist_ok=True)
    filepath = os.path.join(output_dir, filename)

    # Write HTML with Plotly
    fig.write_html(
        filepath,
        include_plotlyjs="cdn",
        full_html=True,
        config={"displayModeBar": False, "responsive": True},
    )

    # Inject Inter font from Google Fonts into the <head>
    with open(filepath, "r") as f:
        html = f.read()

    font_link = '<link rel="preconnect" href="https://fonts.googleapis.com">\n<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">\n'

    # Insert after <head>
    html = html.replace("<head>", f"<head>\n{font_link}")

    with open(filepath, "w") as f:
        f.write(html)

    print(f"Saved: {filepath}")


def main():
    """Generate all analysis and charts."""
    print("Generating SALT torpedo analysis...")

    # Income range
    incomes = np.arange(100000, 1000001, 10000)
    donation = 10000

    # Calculate data
    print("Calculating SALT caps...")
    salt_df = calculate_salt_cap_by_income(incomes)

    print("Calculating donation benefits...")
    benefit_df = calculate_donation_benefit(incomes, donation)

    # Save data
    os.makedirs("data", exist_ok=True)
    salt_df.to_csv("data/salt_cap_by_income.csv", index=False)
    benefit_df.to_csv("data/donation_benefit_by_income.csv", index=False)
    print("Saved data to data/")

    # Create and save charts
    print("Creating charts...")

    salt_chart = create_salt_cap_chart(salt_df)
    save_chart_html(salt_chart, "salt_cap.html")

    benefit_chart = create_giving_benefit_chart(benefit_df, donation)
    save_chart_html(benefit_chart, "giving_benefit.html")

    rate_chart = create_effective_rate_chart(benefit_df, donation)
    save_chart_html(rate_chart, "effective_rate.html")

    net_cost_chart = create_net_cost_chart(benefit_df, donation)
    save_chart_html(net_cost_chart, "net_cost.html")

    combined_chart = create_combined_chart(salt_df, benefit_df, donation)
    save_chart_html(combined_chart, "combined.html")

    # Print key findings
    print("\n" + "="*60)
    print("KEY FINDINGS")
    print("="*60)

    # Find the income with max tax savings
    max_savings_idx = benefit_df["tax_savings"].idxmax()
    max_savings_income = benefit_df.loc[max_savings_idx, "income"]
    max_savings = benefit_df.loc[max_savings_idx, "tax_savings"]

    # Find savings at $300k and $700k
    savings_300k = benefit_df[benefit_df["income"] == 300000]["tax_savings"].values[0]
    savings_700k = benefit_df[benefit_df["income"] == 700000]["tax_savings"].values[0]

    net_cost_300k = donation - savings_300k
    net_cost_700k = donation - savings_700k

    print(f"\nFor a ${donation:,} donation:")
    print(f"  - Maximum tax savings: ${max_savings:,.0f} at ${max_savings_income:,} income")
    print(f"  - At $300k income: ${savings_300k:,.0f} savings → ${net_cost_300k:,.0f} net cost")
    print(f"  - At $700k income: ${savings_700k:,.0f} savings → ${net_cost_700k:,.0f} net cost")
    print(f"  - The $700k earner pays ${net_cost_700k - net_cost_300k:,.0f} MORE for the same donation!")

    print("\nCharts saved to docs/")
    print("Done!")


if __name__ == "__main__":
    main()
