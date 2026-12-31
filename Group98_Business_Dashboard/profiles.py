"""Descriptive views calculated from the main notebook's exported records."""
import pandas as pd
from notebook_data import load_export

# Display units and field names, shared by the interface. No segment results
# or profile descriptions are stored here.
METRICS = {
    "ltv_per_month": ("Historical revenue / month", "€"),
    "tenure_months": ("Tenure", "months"),
    "n_renewals": ("Renewals", ""),
    "utilization_rate": ("Utilisation", "%"),
    "avg_weekly_visits": ("Weekly visits", ""),
    "days_since_last_visit": ("Days since last visit", "days"),
    "n_addons": ("Add-ons used", ""),
    "addon_hours": ("Meeting / event hours", "hours"),
    "guest_passes_issued": ("Guest passes", ""),
    "plan_rank": ("Plan rank", ""),
}
PLAN_NAMES = {"hot_desk": "Hot desk", "flex": "Flex", "dedicated_desk": "Dedicated desk",
              "full_time": "Full time", "private_office": "Private office"}
PERSPECTIVES = {
    "cluster_value": ("Value", ["ltv_per_month", "tenure_months", "n_renewals"]),
    "cluster_behaviour": ("Behaviour", ["utilization_rate", "avg_weekly_visits", "days_since_last_visit"]),
    "cluster_service": ("Services", ["n_addons", "addon_hours", "guest_passes_issued"]),
}


def load_data():
    data = load_export()
    data["plan_label"] = data.plan_tier.map(PLAN_NAMES).fillna(data.plan_tier).fillna("Unknown")
    return data


def format_metric(value, field):
    if pd.isna(value):
        return "Unavailable"
    unit = METRICS[field][1]
    if unit == "%":
        return f"{value:.0%}"
    if unit == "€":
        return f"€{value:,.0f}"
    return f"{value:,.1f}" + (f" {unit}" if unit else "")


def perspective_options(data, column):
    """Build readable filter labels from the notebook's observed groups."""
    _, fields = PERSPECTIVES[column]
    labels = {}
    for group_id, group in data.groupby(column, sort=True):
        parts = [format_metric(group[field].median(), field) for field in fields[:2]]
        labels[group_id] = f"Group {group_id} · {' · '.join(parts)}"
    return labels


def distinguishing_metrics(group, reference, limit=3):
    """Rank median differences by the reference spread for descriptive display."""
    rows = []
    for field in METRICS:
        values = reference[field].dropna()
        selected = group[field].dropna()
        if values.empty or selected.empty:
            continue
        baseline, median = values.median(), selected.median()
        spread = values.quantile(.75) - values.quantile(.25)
        if spread <= 0:
            spread = values.std()
        score = abs(median - baseline) / spread if pd.notna(spread) and spread > 0 else 0
        rows.append((score, field, median, baseline))
    return [(field, median, baseline) for _, field, median, baseline
            in sorted(rows, key=lambda row: row[0], reverse=True)[:limit]]


def segment_summary(data):
    return (data.groupby(["segment", "segment_name"], observed=True)
            .agg(members=("member_id", "size"), active_share=("is_active", "mean"),
                 median_utilisation=("utilization_rate", "median"),
                 median_monthly_revenue=("ltv_per_month", "median"),
                 value_records=("ltv_per_month", "count")).reset_index())
