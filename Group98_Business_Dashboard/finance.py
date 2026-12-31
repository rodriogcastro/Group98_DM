"""Descriptive revenue proxies and conditional financial calculations."""
from pathlib import Path
import pandas as pd
import numpy as np

from notebook_data import load_export

def load_segments():
    d = load_export()
    if d.member_id.duplicated().any() or d.segment.isna().any():
        raise ValueError("Expected one labelled row per member")
    return d

def exposure_table(d):
    # Only active members can be eligible for a prospective retention action.
    # Missing historic monthly values are excluded from monetary sums, not treated as zero.
    a = d[d.is_active == True]
    t = a.groupby(["segment", "segment_name"], observed=True).agg(
        active_members=("member_id", "size"),
        observed_value_members=("ltv_per_month", "count"),
        median_monthly_value=("ltv_per_month", "median"),
        observed_monthly_proxy=("ltv_per_month", lambda x: x.sum(min_count=1)),
        median_utilization=("utilization_rate", "median"),
    ).reset_index()
    return t

def conditional_model(exposure, cost, margin, months, uplift):
    """Assume proportional uplift across observed active members and constant monthly rate."""
    if cost <= 0 or not 0 < margin <= 1 or months <= 0 or not 0 <= uplift <= 1:
        raise ValueError("Cost and months must be positive, margin in (0,1], uplift in [0,1].")
    out = exposure.copy()
    potential = out.observed_monthly_proxy * months * margin
    out["incremental_revenue"] = out.observed_monthly_proxy * months * uplift
    out["contribution"] = potential * uplift
    out["net_benefit"] = out.contribution - cost
    out["roi"] = out.net_benefit / cost
    out["break_even_uplift"] = cost / potential.replace(0, np.nan)
    return out
