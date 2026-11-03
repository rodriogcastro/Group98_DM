"""
ACDC – Interactive EDA Dashboard (Deliverable 1, bonus option 3)

Run with:
    pip install streamlit plotly pandas
    streamlit run app.py
or simply press "Run" on this file in VS Code (it launches Streamlit by itself).

Requires the file `acdc_clean.csv` (exported at the end of the EDA notebook)
in the same folder as this script.
"""

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

# Allow running this file directly (e.g. VS Code "Run" button / `python app.py`):
# if Streamlit is not running yet, start it with this script and stop here.
if __name__ == "__main__":
    from streamlit import runtime
    if not runtime.exists():
        import sys
        from streamlit.web import cli as stcli
        sys.argv = ["streamlit", "run", __file__]
        sys.exit(stcli.main())

st.set_page_config(page_title="ACDC – Member Explorer", layout="wide")

TIER_ORDER = ["hot_desk", "flex", "dedicated_desk", "full_time", "private_office"]
BLUE = "#2a78d6"

NUMERIC_VARS = {
    "Lifetime value per month (€)": "ltv_per_month",
    "Lifetime value (€)": "lifetime_value",
    "Utilisation rate": "utilization_rate",
    "Tenure (months)": "tenure_months",
    "Average weekly visits": "avg_weekly_visits",
    "Total visits": "total_visits",
    "Days since last visit": "days_since_last_visit",
    "Number of add-ons": "n_addons",
    "Add-on hours": "addon_hours",
    "Guest passes issued": "guest_passes_issued",
    "Number of renewals": "n_renewals",
    "Age": "age",
    "RFM score": "RFM_score",
}
CATEGORICAL_VARS = {
    "Plan tier": "plan_tier",
    "Status": "status",
    "Country": "country",
    "Industry": "industry",
    "Gender": "gender",
    "Account type": "account_type",
    "Preliminary group": "prelim_group",
    "Anomaly type": "anomaly_type",
}


# ---------------------------------------------------------------- data
@st.cache_data
def load_data(path: str = "acdc_clean.csv") -> pd.DataFrame:
    data = pd.read_csv(path, parse_dates=["membership_start", "membership_end", "last_badge_swipe"])
    data["status"] = np.where(data["is_active"], "Active", "Churned")
    data["account_type"] = np.where(data["is_team_account"], "Team", "Individual")
    for col in ["country", "industry", "gender", "plan_tier"]:
        data[col] = data[col].fillna("Unknown")
    if "anomaly_type" not in data.columns:
        data["anomaly_type"] = "Not computed"
    if "prelim_group" not in data.columns:
        data["prelim_group"] = "Not computed"
    return data


try:
    df = load_data()
except FileNotFoundError:
    st.error("File `acdc_clean.csv` not found. Run the EDA notebook first (it exports this file) "
             "and place it in the same folder as `app.py`.")
    st.stop()

uses_cols = [c for c in df.columns if c.startswith("uses_")]
tiers_present = [t for t in TIER_ORDER if t in df["plan_tier"].unique()]

# ---------------------------------------------------------------- sidebar filters
st.sidebar.title("Filters")

sel_tiers = st.sidebar.multiselect("Plan tier", tiers_present, default=tiers_present)
sel_status = st.sidebar.radio("Status", ["All", "Active", "Churned"], horizontal=True)
sel_account = st.sidebar.radio("Account type", ["All", "Individual", "Team"], horizontal=True)

countries = sorted(df["country"].unique())
sel_countries = st.sidebar.multiselect("Country", countries, default=countries)

industries = sorted(df["industry"].unique())
sel_industries = st.sidebar.multiselect("Industry", industries, default=industries)

tenure_max = float(np.ceil(df["tenure_months"].max()))
sel_tenure = st.sidebar.slider("Tenure (months)", 0.0, tenure_max, (0.0, tenure_max), step=1.0)

exclude_anomalies = st.sidebar.checkbox("Exclude anomalies (Isolation Forest / LOF)", value=False)

mask = (
    df["plan_tier"].isin(sel_tiers)
    & df["country"].isin(sel_countries)
    & df["industry"].isin(sel_industries)
    & (df["tenure_months"].between(*sel_tenure) | df["tenure_months"].isna())
)
if sel_status != "All":
    mask &= df["status"] == sel_status
if sel_account != "All":
    mask &= df["account_type"] == sel_account
if exclude_anomalies and "anomaly_type" in df:
    mask &= df["anomaly_type"].isin(["Normal", "Not computed"])

fdf = df[mask]
st.sidebar.markdown(f"**{len(fdf):,} of {len(df):,} members selected**")

# ---------------------------------------------------------------- header & KPIs
st.title("ACDC – Coworking Member Explorer")
st.caption("Interactive exploration of the cleaned ACDC membership data (EDA, Deliverable 1).")

if fdf.empty:
    st.warning("No members match the current filters.")
    st.stop()

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Members", f"{len(fdf):,}")
k2.metric("Active", f"{fdf['is_active'].mean() * 100:.0f}%")
k3.metric("Median value / month", f"{fdf['ltv_per_month'].median():,.0f} €")
k4.metric("Median utilisation", f"{fdf['utilization_rate'].median() * 100:.0f}%")
k5.metric("Median tenure", f"{fdf['tenure_months'].median():.0f} months")

tab_dist, tab_comp, tab_rel, tab_addons, tab_member = st.tabs(
    ["Distributions", "Compare groups", "Relationships", "Add-ons", "Member drill-down"]
)

# ---------------------------------------------------------------- tab 1: distributions
with tab_dist:
    c1, c2, c3 = st.columns([2, 2, 1])
    var_label = c1.selectbox("Variable", list(NUMERIC_VARS), key="dist_var")
    split_label = c2.selectbox("Split by", ["None"] + list(CATEGORICAL_VARS), key="dist_split")
    use_log = c3.checkbox("Log scale (log(1 + x))", value=var_label.startswith("Lifetime"), key="dist_log")

    var = NUMERIC_VARS[var_label]
    plot_df = fdf[[var] + ([CATEGORICAL_VARS[split_label]] if split_label != "None" else [])].dropna(subset=[var])
    x_col = var
    if use_log:
        plot_df = plot_df.assign(**{f"log1p_{var}": np.log1p(plot_df[var].clip(lower=0))})
        x_col = f"log1p_{var}"
    color = CATEGORICAL_VARS[split_label] if split_label != "None" else None
    cat_orders = {"plan_tier": TIER_ORDER}

    left, right = st.columns(2)
    hist = px.histogram(plot_df, x=x_col, color=color, nbins=50, barmode="overlay", opacity=0.7,
                        category_orders=cat_orders, color_discrete_sequence=None if color else [BLUE],
                        title=f"Distribution of {var_label}")
    left.plotly_chart(hist)
    box = px.box(plot_df, x=color, y=x_col, color=color, category_orders=cat_orders,
                 color_discrete_sequence=None if color else [BLUE], points=False,
                 title=f"{var_label}" + (f" by {split_label}" if color else ""))
    right.plotly_chart(box)

    st.dataframe(fdf[var].describe().to_frame(var_label).T.round(2))

# ---------------------------------------------------------------- tab 2: compare groups
with tab_comp:
    c1, c2, c3 = st.columns(3)
    group_label = c1.selectbox("Group by", list(CATEGORICAL_VARS), key="comp_group")
    metric_label = c2.selectbox("Metric", list(NUMERIC_VARS), key="comp_metric")
    agg = c3.radio("Statistic", ["median", "mean"], horizontal=True, key="comp_agg")

    group, metric = CATEGORICAL_VARS[group_label], NUMERIC_VARS[metric_label]
    summary = (fdf.groupby(group)
                  .agg(value=(metric, agg), members=(metric, "size"))
                  .reset_index())
    if group == "plan_tier":
        summary[group] = pd.Categorical(summary[group], TIER_ORDER + ["Unknown"], ordered=True)
        summary = summary.sort_values(group)
    else:
        summary = summary.sort_values("value")

    bar = px.bar(summary, x="value", y=group, orientation="h", text="members",
                 color_discrete_sequence=[BLUE], hover_data={"members": True},
                 title=f"{agg.capitalize()} {metric_label} by {group_label} (labels = number of members)")
    bar.update_layout(xaxis_title=f"{agg} {metric_label}", yaxis_title="")
    st.plotly_chart(bar)

    st.markdown("**Profile table** (medians)")
    profile_cols = ["ltv_per_month", "utilization_rate", "tenure_months", "avg_weekly_visits",
                    "n_addons", "n_renewals"]
    profile = fdf.groupby(group)[profile_cols].median().round(2)
    profile.insert(0, "members", fdf[group].value_counts())
    profile.insert(1, "% active", (fdf.groupby(group)["is_active"].mean() * 100).round(0))
    st.dataframe(profile)

# ---------------------------------------------------------------- tab 3: relationships
with tab_rel:
    c1, c2, c3, c4 = st.columns(4)
    x_label = c1.selectbox("X axis", list(NUMERIC_VARS), index=5, key="rel_x")
    y_label = c2.selectbox("Y axis", list(NUMERIC_VARS), index=1, key="rel_y")
    col_label = c3.selectbox("Colour by", list(CATEGORICAL_VARS), key="rel_color")
    log_axes = c4.checkbox("Log scale on both axes", value=True, key="rel_log")

    xv, yv, cv = NUMERIC_VARS[x_label], NUMERIC_VARS[y_label], CATEGORICAL_VARS[col_label]
    rel_cols = list(dict.fromkeys([xv, yv, cv, "member_id", "plan_tier"]))   # avoid duplicate columns
    rel_df = fdf[rel_cols].dropna(subset=[xv, yv])
    if len(rel_df) > 5000:
        rel_df = rel_df.sample(5000, random_state=42)
        st.caption("Showing a random sample of 5,000 members for readability.")
    if xv == yv:
        st.info("Choose two different variables for the X and Y axes.")
    else:
        if log_axes:
            rel_df = rel_df.assign(**{xv: np.log1p(rel_df[xv].clip(lower=0)),
                                      yv: np.log1p(rel_df[yv].clip(lower=0))})
        scatter = px.scatter(rel_df, x=xv, y=yv, color=cv, opacity=0.6, category_orders={"plan_tier": TIER_ORDER},
                             hover_data=["member_id", "plan_tier"],
                             labels={xv: ("log(1 + " if log_axes else "") + x_label + (")" if log_axes else ""),
                                     yv: ("log(1 + " if log_axes else "") + y_label + (")" if log_axes else "")},
                             title=f"{y_label} vs {x_label}")
        scatter.update_traces(marker=dict(size=6))
        st.plotly_chart(scatter)

# ---------------------------------------------------------------- tab 4: add-ons
with tab_addons:
    split_label = st.selectbox("Compare add-on usage by", ["None"] + list(CATEGORICAL_VARS), key="addon_split")
    if split_label == "None":
        usage = (fdf[uses_cols].mean() * 100).sort_values().reset_index()
        usage.columns = ["add_on", "pct_members"]
        fig = px.bar(usage, x="pct_members", y="add_on", orientation="h", text_auto=".1f",
                     color_discrete_sequence=[BLUE], title="Share of members using each add-on (%)")
    else:
        grp = CATEGORICAL_VARS[split_label]
        usage = (fdf.groupby(grp)[uses_cols].mean() * 100).round(1)
        usage_long = usage.reset_index().melt(id_vars=grp, var_name="add_on", value_name="pct_members")
        fig = px.density_heatmap(usage_long, x="add_on", y=grp, z="pct_members", histfunc="avg",
                                 text_auto=".0f", color_continuous_scale="Blues",
                                 category_orders={"plan_tier": TIER_ORDER},
                                 title=f"Share of members using each add-on (%) by {split_label}")
    fig.update_layout(xaxis_title="", yaxis_title="")
    st.plotly_chart(fig)

# ---------------------------------------------------------------- tab 5: member drill-down
with tab_member:
    st.markdown("Select a member to see their full profile compared with the members of the same plan.")
    member_id = st.selectbox("Member ID", fdf["member_id"].sort_values().tolist(), key="member_id")
    member = fdf.loc[fdf["member_id"] == member_id].iloc[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Plan", str(member["plan_tier"]))
    c2.metric("Status", member["status"])
    c3.metric("Country", str(member["country"]))
    c4.metric("Industry", str(member["industry"]))

    peers = df[df["plan_tier"] == member["plan_tier"]]
    compare_vars = ["ltv_per_month", "utilization_rate", "tenure_months", "avg_weekly_visits",
                    "n_addons", "n_renewals", "days_since_last_visit"]
    comparison = pd.DataFrame({
        "This member": member[compare_vars].astype(float),
        f"Median of {member['plan_tier']} members": peers[compare_vars].median(),
    }).round(2)
    st.dataframe(comparison)

    used = [c.replace("uses_", "").replace("_", " ") for c in uses_cols if bool(member[c])]
    st.markdown("**Add-ons used:** " + (", ".join(used) if used else "none"))
    extra = []
    if "prelim_group" in member:
        extra.append(f"Preliminary group: **{member['prelim_group']}**")
    if "anomaly_type" in member:
        extra.append(f"Anomaly type: **{member['anomaly_type']}**")
    if extra:
        st.markdown(" · ".join(extra))

    with st.expander("All raw fields"):
        st.dataframe(member.to_frame("value").astype(str))

# ---------------------------------------------------------------- export
st.divider()
st.download_button("Download filtered members (CSV)", fdf.to_csv(index=False).encode("utf-8"),
                   file_name="acdc_filtered_members.csv", mime="text/csv")