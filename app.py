
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="Zippto | Night Owl Analytics",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------- DARK NAVY THEME ----------------
st.markdown("""
<style>
.stApp {
    background: #081426;
    color: #F1F5F9;
}
[data-testid="stSidebar"] {
    background: #101F35;
}
h1, h2, h3, p, label, .stMarkdown {
    color: #F1F5F9;
}
[data-testid="stMetric"] {
    background: #142842;
    border: 1px solid #294563;
    padding: 18px;
    border-radius: 12px;
}
[data-testid="stMetricLabel"] {
    color: #B9C9DC !important;
}
[data-testid="stMetricValue"] {
    color: #FFFFFF !important;
}
[data-testid="stDataFrame"] {
    background: #142842;
}
.insight-card {
    background: #142842;
    border: 1px solid #34516F;
    border-radius: 12px;
    padding: 18px;
    min-height: 110px;
    color: #F1F5F9;
}
.insight-title {
    color: #9FC5EA;
    font-size: 14px;
    margin-bottom: 8px;
}
.insight-value {
    color: #FFFFFF;
    font-size: 19px;
    font-weight: 600;
}
.small-note {
    color: #AFC2D8;
    font-size: 13px;
}
</style>
""", unsafe_allow_html=True)

# ---------------- LOAD DATA ----------------
DATA_PATH = (
    Path(__file__).parent
    / "Data"
    / "processed"
    / "dashboard_summary.csv"
)

@st.cache_data
def load_data():
    data = pd.read_csv(DATA_PATH)

    data["order_date"] = pd.to_datetime(
        data["order_date"], errors="coerce"
    )

    data["city"] = data["city"].astype(str).str.strip()
    data["time_period"] = (
        data["time_period"].astype(str).str.strip().str.title()
    )

    numeric_cols = [
        "orders", "gmv", "discount", "delivery_fee",
        "net_revenue", "contribution_margin", "on_time_rate"
    ]

    for col in numeric_cols:
        data[col] = pd.to_numeric(
            data[col], errors="coerce"
        ).fillna(0)

    # Convert fractional rates such as 0.69 into 69%
    if data["on_time_rate"].max() <= 1:
        data["on_time_rate"] = data["on_time_rate"] * 100

    return data.dropna(subset=["order_date"])

try:
    df = load_data()
except Exception as error:
    st.error(f"Unable to load dashboard data: {error}")
    st.stop()

# ---------------- HEADER ----------------
st.markdown("""
<h1 style="color:#FFFFFF; margin-bottom:0;">
🌙 ZIPTTO | NIGHT OWL ANALYTICS
</h1>
<p style="color:#AFC2D8; font-size:16px;">
Night Operations • Business Performance • Experiment Analysis
</p>
""", unsafe_allow_html=True)

st.divider()

# ---------------- SIDEBAR FILTERS ----------------
st.sidebar.markdown("## 🎛️ Dashboard Filters")
st.sidebar.caption("Customize your analysis")

min_date = df["order_date"].min().date()
max_date = df["order_date"].max().date()

date_range = st.sidebar.date_input(
    "Select Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

cities = sorted(df["city"].unique())

selected_cities = st.sidebar.multiselect(
    "Select City",
    options=cities,
    default=cities
)

selected_period = st.sidebar.selectbox(
    "Select Time Period",
    ["All", "Day", "Night"]
)

# ---------------- FILTER DATA ----------------
filtered = df.copy()

if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    start_date, end_date = date_range
    filtered = filtered[
        (filtered["order_date"].dt.date >= start_date) &
        (filtered["order_date"].dt.date <= end_date)
    ]

if selected_cities:
    filtered = filtered[
        filtered["city"].isin(selected_cities)
    ]
else:
    filtered = filtered.iloc[0:0]

if selected_period != "All":
    filtered = filtered[
        filtered["time_period"] == selected_period
    ]

if filtered.empty:
    st.warning("No data found for the selected filters.")
    st.stop()

# ---------------- KPI CALCULATIONS ----------------
total_orders = filtered["orders"].sum()
total_gmv = filtered["gmv"].sum()
total_revenue = filtered["net_revenue"].sum()
total_cm = filtered["contribution_margin"].sum()

aov = total_gmv / total_orders if total_orders else 0
cm_per_order = total_cm / total_orders if total_orders else 0

on_time_rate = (
    (filtered["on_time_rate"] * filtered["orders"]).sum()
    / total_orders
    if total_orders else 0
)

# ---------------- KPI CARDS ----------------
st.markdown("### 📊 Business Performance Overview")

k1, k2, k3, k4 = st.columns(4)

k1.metric("Total Orders", f"{total_orders:,.0f}")
k2.metric("Total GMV", f"₹{total_gmv:,.0f}")
k3.metric("Average Order Value", f"₹{aov:,.2f}")
k4.metric("CM per Order", f"₹{cm_per_order:,.2f}")

k5, k6 = st.columns(2)

k5.metric("Net Revenue", f"₹{total_revenue:,.0f}")
k6.metric("On-Time Delivery", f"{on_time_rate:.2f}%")

st.divider()

# ---------------- CHART STYLE ----------------
chart_layout = dict(
    template="plotly_dark",
    paper_bgcolor="#101F35",
    plot_bgcolor="#101F35",
    font=dict(
        family="Arial",
        size=13,
        color="#F1F5F9"
    ),
    title_font=dict(size=18, color="#FFFFFF"),
    margin=dict(l=35, r=25, t=65, b=45),
    legend=dict(
        font=dict(color="#F1F5F9", size=12),
        orientation="h",
        y=-0.25
    ),
    xaxis=dict(
        tickfont=dict(color="#DCE7F3"),
        title_font=dict(color="#FFFFFF"),
        gridcolor="#263F5D"
    ),
    yaxis=dict(
        tickfont=dict(color="#DCE7F3"),
        title_font=dict(color="#FFFFFF"),
        gridcolor="#263F5D"
    )
)

# ---------------- DAILY ORDER TREND ----------------
st.markdown("### 📈 Order Trends")

daily = (
    filtered.groupby(
        ["order_date", "time_period"], as_index=False
    )["orders"].sum()
)

fig_daily = px.line(
    daily,
    x="order_date",
    y="orders",
    color="time_period",
    markers=True,
    color_discrete_map={
        "Day": "#35B6E8",
        "Night": "#A78BFA"
    },
    title="Daily Orders – Day vs Night",
    labels={
        "order_date": "Date",
        "orders": "Orders",
        "time_period": "Period"
    }
)

fig_daily.update_layout(**chart_layout)
st.plotly_chart(fig_daily, use_container_width=True)

# ---------------- CITY PERFORMANCE ----------------
st.markdown("### 🏙️ City Performance")

city_summary = (
    filtered.groupby("city", as_index=False)
    .agg(
        orders=("orders", "sum"),
        gmv=("gmv", "sum"),
        contribution_margin=("contribution_margin", "sum"),
        weighted_ontime=("on_time_rate",
                         lambda x: 0)
    )
)

# Correct weighted on-time calculation
weighted_city = (
    filtered.assign(
        weighted_ontime=(
            filtered["on_time_rate"] * filtered["orders"]
        )
    )
    .groupby("city", as_index=False)
    .agg(
        weighted_ontime=("weighted_ontime", "sum"),
        city_orders=("orders", "sum")
    )
)

city_summary = city_summary.drop(
    columns=["weighted_ontime"]
).merge(weighted_city, on="city", how="left")

city_summary["cm_per_order"] = (
    city_summary["contribution_margin"]
    / city_summary["orders"].replace(0, pd.NA)
)

city_summary["aov"] = (
    city_summary["gmv"]
    / city_summary["orders"].replace(0, pd.NA)
)

city_summary["on_time_rate"] = (
    city_summary["weighted_ontime"]
    / city_summary["city_orders"].replace(0, pd.NA)
)

c1, c2 = st.columns(2)

with c1:
    fig_city = px.bar(
        city_summary.sort_values("orders"),
        x="orders",
        y="city",
        orientation="h",
        color="orders",
        color_continuous_scale="Blues",
        title="Orders by City",
        labels={"orders": "Orders", "city": "City"}
    )
    fig_city.update_layout(**chart_layout)
    st.plotly_chart(fig_city, use_container_width=True)

with c2:
    fig_cm = px.bar(
        city_summary.sort_values("cm_per_order"),
        x="cm_per_order",
        y="city",
        orientation="h",
        color="cm_per_order",
        color_continuous_scale="RdYlGn",
        title="Contribution Margin per Order by City",
        labels={
            "cm_per_order": "CM per Order (₹)",
            "city": "City"
        }
    )
    fig_cm.update_layout(**chart_layout)
    st.plotly_chart(fig_cm, use_container_width=True)

# ---------------- DAY VS NIGHT ----------------
st.markdown("### 🌞 Day vs 🌙 Night Comparison")

comparison = (
    filtered.groupby("time_period", as_index=False)
    .agg(
        orders=("orders", "sum"),
        gmv=("gmv", "sum"),
        contribution_margin=("contribution_margin", "sum")
    )
)

comparison["aov"] = (
    comparison["gmv"] /
    comparison["orders"].replace(0, pd.NA)
)

comparison["cm_per_order"] = (
    comparison["contribution_margin"] /
    comparison["orders"].replace(0, pd.NA)
)

c3, c4 = st.columns(2)

with c3:
    fig_compare = px.bar(
        comparison,
        x="time_period",
        y="orders",
        color="time_period",
        color_discrete_map={
            "Day": "#35B6E8",
            "Night": "#A78BFA"
        },
        title="Day vs Night Orders",
        labels={
            "time_period": "Period",
            "orders": "Orders"
        }
    )
    fig_compare.update_layout(**chart_layout)
    st.plotly_chart(fig_compare, use_container_width=True)

with c4:
    fig_aov = px.bar(
        comparison,
        x="time_period",
        y="aov",
        color="time_period",
        color_discrete_map={
            "Day": "#35B6E8",
            "Night": "#A78BFA"
        },
        title="Average Order Value – Day vs Night",
        labels={
            "time_period": "Period",
            "aov": "AOV (₹)"
        }
    )
    fig_aov.update_layout(**chart_layout)
    st.plotly_chart(fig_aov, use_container_width=True)

# ---------------- CITY TABLE ----------------
st.markdown("### 📋 City Performance Details")

display_table = city_summary[
    [
        "city", "orders", "gmv", "aov",
        "cm_per_order", "on_time_rate"
    ]
].copy()

display_table.columns = [
    "City",
    "Orders",
    "GMV (₹)",
    "AOV (₹)",
    "CM per Order (₹)",
    "On-Time Rate (%)"
]

display_table["Orders"] = display_table["Orders"].map(
    lambda x: f"{x:,.0f}"
)

for col in ["GMV (₹)", "AOV (₹)", "CM per Order (₹)"]:
    display_table[col] = display_table[col].map(
        lambda x: f"₹{x:,.2f}" if pd.notna(x) else "—"
    )

display_table["On-Time Rate (%)"] = (
    display_table["On-Time Rate (%)"].map(
        lambda x: f"{x:.2f}%" if pd.notna(x) else "—"
    )
)

st.dataframe(
    display_table,
    use_container_width=True,
    hide_index=True
)

# ---------------- BUSINESS INSIGHTS ----------------
st.markdown("### 💡 Key Business Insights")

if not city_summary.empty:
    best_city = city_summary.loc[
        city_summary["orders"].idxmax()
    ]

    worst_cm_city = city_summary.loc[
        city_summary["cm_per_order"].idxmin()
    ]

    best_delivery_city = city_summary.loc[
        city_summary["on_time_rate"].idxmax()
    ]

    i1, i2, i3 = st.columns(3)

    with i1:
        st.markdown(f"""
        <div class="insight-card">
            <div class="insight-title">🏆 Highest Order Volume</div>
            <div class="insight-value">{best_city['city']}</div>
            <p>{best_city['orders']:,.0f} orders</p>
        </div>
        """, unsafe_allow_html=True)

    with i2:
        st.markdown(f"""
        <div class="insight-card">
            <div class="insight-title">⚠️ Lowest CM per Order</div>
            <div class="insight-value">{worst_cm_city['city']}</div>
            <p>₹{worst_cm_city['cm_per_order']:,.2f} per order</p>
        </div>
        """, unsafe_allow_html=True)

    with i3:
        st.markdown(f"""
        <div class="insight-card">
            <div class="insight-title">🚚 Highest On-Time Delivery</div>
            <div class="insight-value">{best_delivery_city['city']}</div>
            <p>{best_delivery_city['on_time_rate']:.2f}% on time</p>
        </div>
        """, unsafe_allow_html=True)

st.divider()

st.markdown("""
<p class="small-note">
Zippto Night Owl Analytics | Interactive Business Intelligence Dashboard
</p>
""", unsafe_allow_html=True)
