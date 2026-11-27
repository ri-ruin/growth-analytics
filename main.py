import streamlit as st
import plotly.express as px
import pandas as pd

from src.data import get_checkins, create_dataframe


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Personal Growth Analytics",
    page_icon="📈",
    layout="wide",
)

st.title("Personal Growth Analytics")
st.caption("Experience → Evidence → Reflection → Adjustment → Application")


# --------------------------------------------------
# DEVELOPMENT DIMENSIONS
# --------------------------------------------------

categories = {
    "Competency Development": [
        "Creating & Innovating",
        "Relating & Networking",
        "Initiating Action",
        "Coping with Setbacks",
    ],
    "Behavioural Development": [
        "Proactivity",
        "Execution & Consistency",
        "Communication & Collaboration",
    ],
    "Personal Development": [
        "Confidence",
        "Self-awareness",
        "Stress Management",
    ],
    "Learning Effectiveness": [
        "Practical Application",
        "Learning Integration",
    ],
}

all_dimensions = [
    dimension
    for dimensions in categories.values()
    for dimension in dimensions
]


# --------------------------------------------------
# DATA RETRIEVAL
# --------------------------------------------------

@st.cache_data(ttl=60)
def load_data():
    pages = get_checkins()
    return create_dataframe(pages)


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("Dashboard Controls")

if st.sidebar.button("↻ Refresh data", use_container_width=True):
    st.cache_data.clear()
    st.rerun()


# --------------------------------------------------
# LOAD DATA
# --------------------------------------------------

try:
    df = load_data()

except Exception as error:
    st.error(f"Could not retrieve Notion data: {error}")
    st.stop()


if df.empty:
    st.warning("No check-in records found.")
    st.stop()


df = df.sort_values("Date").reset_index(drop=True)

for dimension in all_dimensions:
    if dimension in df.columns:
        df[dimension] = pd.to_numeric(
            df[dimension],
            errors="coerce",
        )


# --------------------------------------------------
# SUMMARY METRICS
# --------------------------------------------------

latest_checkin = df.iloc[-1]

latest_date = latest_checkin["Date"]

latest_type = latest_checkin.get(
    "Check-in Type",
    "Unknown",
)

rated_dimensions = latest_checkin[all_dimensions].notna().sum()

st.subheader("Development Overview")

col1, col2, col3 = st.columns(3)

col1.metric(
    "Recorded Check-ins",
    len(df),
)

col2.metric(
    "Latest Check-in",
    latest_date.strftime("%d %b %Y"),
)

col3.metric(
    "Dimensions Rated",
    f"{rated_dimensions}/12",
)

st.caption(f"Latest entry type: {latest_type}")


# --------------------------------------------------
# DATE FILTER
# --------------------------------------------------

st.sidebar.subheader("Date Range")

min_date = df["Date"].min().date()
max_date = df["Date"].max().date()

selected_range = st.sidebar.date_input(
    "Select period",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

if isinstance(selected_range, (tuple, list)):
    if len(selected_range) == 2:
        start_date, end_date = selected_range
    else:
        start_date = end_date = selected_range[0]
else:
    start_date = end_date = selected_range


filtered_df = df[
    (df["Date"].dt.date >= start_date)
    & (df["Date"].dt.date <= end_date)
].copy()


if filtered_df.empty:
    st.warning("No check-ins exist within this date range.")


# --------------------------------------------------
# CHART FUNCTION
# --------------------------------------------------

def display_chart(data, title, dimensions):

    available = [
        dimension
        for dimension in dimensions
        if dimension in data.columns
    ]

    if not available:
        st.warning("No relevant dimensions found.")
        return

    if data[available].notna().sum().sum() == 0:
        st.info("No ratings available for this period.")
        return

    fig = px.line(
        data,
        x="Date",
        y=available,
        markers=True,
        title=title,
    )

    fig.update_layout(
        yaxis_title="Rating (1–10)",
        xaxis_title="Check-in Date",
        yaxis=dict(
            range=[0, 10],
            dtick=1,
        ),
        hovermode="x unified",
        legend_title="Dimension",
        margin=dict(l=20, r=20, t=60, b=20),
    )

    st.plotly_chart(
        fig,
        use_container_width=True,
    )


# --------------------------------------------------
# CATEGORY ANALYTICS
# --------------------------------------------------

st.divider()

st.header("Development Over Time")

st.caption(
    f"Showing data from {start_date.strftime('%d %b %Y')} "
    f"to {end_date.strftime('%d %b %Y')}."
)

tabs = st.tabs(list(categories.keys()))

for tab, (category, dimensions) in zip(
    tabs,
    categories.items(),
):

    with tab:
        display_chart(
            filtered_df,
            category,
            dimensions,
        )


# --------------------------------------------------
# INDIVIDUAL DIMENSION COMPARISON
# --------------------------------------------------

st.divider()

st.header("Individual Dimension Comparison")

selected_dimensions = st.multiselect(
    "Choose dimensions to compare",
    options=all_dimensions,
    default=categories["Competency Development"],
)

if selected_dimensions:
    display_chart(
        filtered_df,
        "Selected Dimensions",
        selected_dimensions,
    )
else:
    st.info("Select at least one dimension.")


# --------------------------------------------------
# BASELINE VS LATEST PROGRESS
# --------------------------------------------------

st.divider()

st.header("Baseline vs Latest Progress")

baseline_rows = df[
    df["Check-in Number"] == 0
]

if baseline_rows.empty:

    st.warning("Initial baseline record not found.")

else:

    baseline = baseline_rows.iloc[0]

    progress_records = []

    for dimension in all_dimensions:

        if dimension not in df.columns:
            continue

        baseline_value = baseline[dimension]

        available_values = df[
            df[dimension].notna()
        ]

        if available_values.empty or pd.isna(baseline_value):
            continue

        latest_value = available_values.iloc[-1][dimension]

        progress_records.append({
            "Dimension": dimension,
            "Baseline": baseline_value,
            "Latest": latest_value,
            "Change": latest_value - baseline_value,
        })

    progress_df = pd.DataFrame(progress_records)

    if not progress_df.empty:

        progress_df["Baseline"] = progress_df["Baseline"].round(2)
        progress_df["Latest"] = progress_df["Latest"].round(2)
        progress_df["Change"] = progress_df["Change"].round(2)

        st.dataframe(
            progress_df,
            hide_index=True,
            use_container_width=True,
        )


# --------------------------------------------------
# CHECK-IN HISTORY
# --------------------------------------------------

st.divider()

st.header("Check-in History")

history_columns = [
    "Check-in",
    "Date",
    "Check-in Type",
    "Check-in Number",
]

available_columns = [
    column
    for column in history_columns
    if column in df.columns
]

with st.expander("View all recorded check-ins"):

    st.dataframe(
        df[available_columns].sort_values(
            "Date",
            ascending=False,
        ),
        hide_index=True,
        use_container_width=True,
    )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "Data source: Notion Development Check-ins | "
    "Refresh to retrieve the latest records."
)

