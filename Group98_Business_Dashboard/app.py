"""Business explorer using the main notebook's output."""
import pandas as pd
import plotly.express as px
import streamlit as st
from profiles import (METRICS, PERSPECTIVES, load_data, format_metric, perspective_options,
                      distinguishing_metrics, segment_summary)
from notebook_data import fingerprint

st.set_page_config(page_title="ACDC Segment Explorer", page_icon="📊", layout="wide")


@st.cache_data
def get_data(source_fingerprint):
    return load_data()


with st.spinner("Loading results from the main notebook. The first run may take a few minutes."):
    data = get_data(fingerprint())
st.title("ACDC | Member segments")
st.caption("Business explorer · Results from the main notebook · Historical snapshot at 31 Dec 2023")

with st.sidebar:
    st.header("Explore members")
    status = st.radio("Membership status", ["All", "Active", "Ended"])
    st.caption("Active means inferred ongoing at the 2023 extraction date.")
    plans = st.multiselect("Plan tiers", sorted(data.plan_label.unique()),
                           default=sorted(data.plan_label.unique()))
    filters = {}
    with st.expander("Advanced perspective filters"):
        st.caption("Each member has one group per perspective. Selections across perspectives are combined.")
        for column, (title, fields) in PERSPECTIVES.items():
            labels = perspective_options(data, column)
            filters[column] = st.multiselect(
                title + " groups", list(labels), default=list(labels),
                format_func=lambda key, labels=labels: labels[key])
            st.caption("Full-data medians · " + " / ".join(METRICS[field][0] for field in fields[:2]))
        st.caption("Group IDs are ordered by the main notebook within each perspective. "
                   "They are separate from final segment IDs.")

view = data[data.plan_label.isin(plans)].copy()
for column, allowed in filters.items():
    view = view[view[column].isin(allowed)]
if status != "All":
    view = view[view.is_active == (status == "Active")]
if view.empty:
    st.warning("No members match. Broaden your filter selections.")
    st.stop()

summary = segment_summary(view)
names = dict(zip(summary.segment, summary.segment_name))
options = list(names)
left, right = st.columns([1, 1.65], gap="large")
with left:
    st.subheader("Segment sizes")
    fig = px.bar(summary.sort_values("members"), x="members", y="segment_name", orientation="h",
                 labels={"members": "Members", "segment_name": ""}, text_auto=",")
    fig.update_layout(height=360, margin=dict(l=0, r=20, t=10, b=10))
    st.plotly_chart(fig, width="stretch")
    st.caption(f"{len(view):,} members in the current view.")

with right:
    st.subheader("Understand a segment")
    chosen = st.selectbox("Choose a segment", options, format_func=lambda key: names[key])
    group = view[view.segment == chosen]
    st.markdown(f"### {names[chosen]}")
    a, b, c = st.columns(3)
    a.metric("Members", f"{len(group):,}")
    b.metric("Share of view", f"{len(group)/len(view):.1%}")
    c.metric("Active at extraction", f"{group.is_active.mean():.0%}")
    plans_mix = group.plan_label.value_counts(normalize=True)
    st.write(f"Most common plan: **{plans_mix.index[0]}** ({plans_mix.iloc[0]:.0%}).")
    st.markdown("**What distinguishes this group?**")
    st.caption("Selected by the size of the median difference relative to the spread in the current view.")
    for field, median, baseline in distinguishing_metrics(group, view):
        st.write(f"**{METRICS[field][0]}** · {format_metric(median, field)} "
                 f"vs {format_metric(baseline, field)} in the current view.")
    st.caption(f"Historical monthly revenue is available for {group.ltv_per_month.notna().sum():,} "
               f"of {len(group):,} members. Medians exclude missing values.")

with st.expander("Plan mix"):
    mix = plans_mix.rename_axis("Plan").reset_index(name="Share")
    mix["Share"] *= 100
    st.plotly_chart(px.bar(mix, x="Share", y="Plan", orientation="h",
                           labels={"Share": "Share of segment (%)"}), width="stretch")

with st.expander("Detailed comparison"):
    rows = [{"Measure": label, "Selected segment": format_metric(group[field].median(), field),
             "Current view": format_metric(view[field].median(), field)}
            for field, (label, _) in METRICS.items()]
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

with st.expander("Member lookup and exports"):
    member = st.selectbox("Member ID", sorted(view.member_id))
    row = view.loc[view.member_id == member].iloc[0]
    st.write(f"{row.segment_name} · {row.plan_label} · {'Active' if row.is_active else 'Ended'}")
    st.download_button("Export segment summary", summary.to_csv(index=False).encode(),
                       "segment_summary.csv", "text/csv")
    st.download_button("Export selected members", view.to_csv(index=False).encode(),
                       "selected_members.csv", "text/csv")

with st.expander("How to read this dashboard"):
    st.markdown("""
- **Utilisation** is actual visits divided by entitled visits in the last period.
- **Historical revenue / month** is total recorded revenue divided by tenure in months.
- **Tenure** uses a minimum of one month in the source analysis.
- **Active** means the membership was inferred to be ongoing at the 2023 extraction date.
- **Current view** includes all members matching the sidebar filters.
- Segment names come from the main notebook. The comparisons describe the selected records and do not establish causes or predict future behaviour.
""")
