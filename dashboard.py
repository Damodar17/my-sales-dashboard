import datetime as dt
import pandas as pd
import streamlit as st
import plotly.express as px

# ======================================================
# Streamlit Page Configuration
# ======================================================
st.set_page_config(
    page_title="📊 Sales Insights Dashboard",
    layout="wide",
    page_icon="💼"
)

# ======================================================
# Custom CSS (KPI hover + Premium Sidebar)
# ======================================================
st.markdown("""
    <style>
    /* KPI cards */
    .kpi-card {
        background: linear-gradient(135deg, #ffffff 0%, #f3f6fa 100%);
        padding: 20px;
        border-radius: 16px;
        text-align: center;
        box-shadow: 0 4px 12px rgba(0,0,0,0.05);
        transition: all 0.3s ease-in-out;
        cursor: pointer;
    }
    .kpi-card:hover {
        transform: translateY(-5px) scale(1.03);
        box-shadow: 0 8px 20px rgba(0,0,0,0.15);
        background: linear-gradient(135deg, #e3f2fd 0%, #f3f6fa 100%);
    }
    .kpi-value {
        font-size: 24px;
        font-weight: bold;
        color: #1a237e;
        transition: color 0.3s ease-in-out;
    }
    .kpi-card:hover .kpi-value {
        color: #0d47a1;
    }
    .kpi-label {
        font-size: 14px;
        color: #555;
    }

    /* Sidebar background with gradient */
    [data-testid="stSidebar"] {
        background: linear-gradient(160deg, #e3f2fd 0%, #bbdefb 100%);
        border-right: 2px solid #90caf9;
        padding: 15px;
    }
    /* Sidebar header */
    .sidebar-header {
        font-size: 22px;
        font-weight: 800;
        color: #0d47a1;
        text-align: center;
        padding: 10px;
        border-radius: 10px;
        background: linear-gradient(90deg, #42a5f5, #1e88e5);
        color: white;
        margin-bottom: 20px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.2);
    }
    /* Filter box (Glassmorphism card style) */
    .filter-box {
        background: rgba(255, 255, 255, 0.65);
        backdrop-filter: blur(10px);
        padding: 15px;
        margin-bottom: 18px;
        border-radius: 16px;
        box-shadow: 0 4px 10px rgba(0,0,0,0.1);
        transition: all 0.3s ease-in-out;
        border: 1px solid rgba(255, 255, 255, 0.3);
    }
    .filter-box:hover {
        transform: translateY(-4px) scale(1.02);
        box-shadow: 0 8px 16px rgba(0,0,0,0.15);
    }
    /* Filter label */
    .filter-label {
        font-size: 15px;
        font-weight: 700;
        color: #1565c0;
        margin-bottom: 8px;
        display: block;
    }
    /* Multiselect & Date input */
    .stMultiSelect div, .stDateInput div {
        font-size: 14px !important;
        border-radius: 10px !important;
    }
    </style>
""", unsafe_allow_html=True)

# ======================================================
# Data Loader
# ======================================================
@st.cache_data
def load_data(path: str = "sales_dataset.csv") -> pd.DataFrame:
    df = pd.read_csv(path)
    # Dates & numerics
    if "Date" in df.columns:
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    for col in ["Quantity", "Unit Price", "Sales", "Profit"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    # Derived time columns (safe)
    if "Date" in df.columns:
        df["Month"] = df["Date"].dt.to_period("M").dt.to_timestamp()
        df["Year"] = df["Date"].dt.year
        df["Weekday"] = df["Date"].dt.day_name()
    else:
        # Keep columns present; avoid KeyErrors later
        df["Month"] = pd.NaT
        df["Year"] = pd.NA
        df["Weekday"] = pd.NA
    return df

df = load_data()

# ======================================================
# Sidebar Filters (Styled + Safe Defaults)
# ======================================================
st.sidebar.image("https://upload.wikimedia.org/wikipedia/commons/a/a7/React-icon.svg", width=100)
st.sidebar.markdown("<div class='sidebar-header'>⚡ Dashboard Filters</div>", unsafe_allow_html=True)

regions = sorted(df["Region"].dropna().unique()) if "Region" in df.columns else []
categories = sorted(df["Category"].dropna().unique()) if "Category" in df.columns else []
reps = sorted(df["Sales Rep"].dropna().unique()) if "Sales Rep" in df.columns else []

# Date bounds (safe)
if "Date" in df.columns and df["Date"].notna().any():
    min_dt = pd.to_datetime(df["Date"].min())
    max_dt = pd.to_datetime(df["Date"].max())
    min_date = (min_dt.to_pydatetime().date()
                if pd.notna(min_dt) else dt.date(2000, 1, 1))
    max_date = (max_dt.to_pydatetime().date()
                if pd.notna(max_dt) else dt.date.today())
else:
    min_date, max_date = dt.date(2000, 1, 1), dt.date.today()

with st.sidebar:
    with st.container():
        st.markdown("<div class='filter-box'><label class='filter-label'>🌍 Region(s)</label>", unsafe_allow_html=True)
        sel_regions = st.multiselect("", regions, default=regions, label_visibility="collapsed")
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div class='filter-box'><label class='filter-label'>📦 Category(ies)</label>", unsafe_allow_html=True)
        sel_categories = st.multiselect("", categories, default=categories, label_visibility="collapsed")
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div class='filter-box'><label class='filter-label'>🧑‍💼 Sales Rep(s)</label>", unsafe_allow_html=True)
        sel_reps = st.multiselect("", reps, default=reps, label_visibility="collapsed")
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div class='filter-box'><label class='filter-label'>📅 Date Range</label>", unsafe_allow_html=True)
        date_range = st.date_input("", [min_date, max_date], label_visibility="collapsed")
        st.markdown("</div>", unsafe_allow_html=True)

        # Reset button (works across Streamlit versions)
        if st.button("🔄 Reset Filters", use_container_width=True):
            if hasattr(st, "rerun"):
                st.rerun()
            else:
                st.experimental_rerun()

# ======================================================
# Apply Filters (Safe)
# ======================================================
d = df.copy()

if sel_regions and "Region" in d.columns:
    d = d[d["Region"].isin(sel_regions)]
if sel_categories and "Category" in d.columns:
    d = d[d["Category"].isin(sel_categories)]
if sel_reps and "Sales Rep" in d.columns:
    d = d[d["Sales Rep"].isin(sel_reps)]

if isinstance(date_range, (list, tuple)) and len(date_range) == 2 and "Date" in d.columns:
    start, end = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
    d = d[(d["Date"] >= start) & (d["Date"] <= end)]

if d.empty:
    st.warning("⚠️ No data available for the selected filters.")
    st.stop()

# ======================================================
# KPIs
# ======================================================
st.title("📊 Sales Insights Dashboard")

total_sales = float(d["Sales"].sum()) if "Sales" in d.columns else 0.0
total_profit = float(d["Profit"].sum()) if "Profit" in d.columns else 0.0
units_sold = int(d["Quantity"].sum()) if "Quantity" in d.columns else 0
transactions = len(d)
avg_sale_value = float(d["Sales"].mean()) if "Sales" in d.columns and transactions else 0.0
gross_margin_pct = round((total_profit / total_sales) * 100, 2) if total_sales else 0.0

kpi_data = [
    ("💰 Total Sales", f"{total_sales:,.0f}"),
    ("🏷️ Total Profit", f"{total_profit:,.0f}"),
    ("📦 Units Sold", f"{units_sold:,}"),
    ("🧾 Avg Sale Value", f"{avg_sale_value:,.0f}"),
    ("📈 Gross Margin %", f"{gross_margin_pct:.2f}%"),
]

cols = st.columns(len(kpi_data))
for col, (label, value) in zip(cols, kpi_data):
    col.markdown(
        f"<div class='kpi-card'><div class='kpi-value'>{value}</div><div class='kpi-label'>{label}</div></div>",
        unsafe_allow_html=True
    )

st.markdown("---")

# ======================================================
# Tabs for Analysis
# ======================================================
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "📅 Trends", "📦 Categories", "🌍 Regions",
    "🏆 Products", "🔮 Forecast", "💹 Distribution"
])

# ---- Trends ----
with tab1:
    if "Month" in d.columns and "Sales" in d.columns:
        monthly = d.groupby("Month", as_index=False)["Sales"].sum()
        fig_month = px.line(monthly, x="Month", y="Sales", title="Monthly Sales Trend", template="plotly_white")
        st.plotly_chart(fig_month, use_container_width=True)
    else:
        st.info("Monthly trend unavailable (missing Date/Month or Sales).")

# ---- Categories ----
with tab2:
    if "Category" in d.columns and "Sales" in d.columns:
        cat_sales = d.groupby("Category", as_index=False)["Sales"].sum().sort_values("Sales", ascending=False)
        fig_cat = px.bar(cat_sales, x="Category", y="Sales", title="Sales by Category", template="plotly_white")
        st.plotly_chart(fig_cat, use_container_width=True)
    else:
        st.info("Category analysis unavailable (missing Category/Sales).")

# ---- Regions ----
with tab3:
    if "Region" in d.columns and "Sales" in d.columns:
        reg_sales = d.groupby("Region", as_index=False)["Sales"].sum().sort_values("Sales", ascending=False)
        fig_reg = px.bar(reg_sales, x="Region", y="Sales", title="Sales by Region", template="plotly_white")
        st.plotly_chart(fig_reg, use_container_width=True)
    else:
        st.info("Region analysis unavailable (missing Region/Sales).")

# ---- Products ----
with tab4:
    if "Product" in d.columns and "Sales" in d.columns:
        top_products = d.groupby("Product", as_index=False)["Sales"].sum().nlargest(10, "Sales")
        fig_prod = px.bar(
            top_products, x="Sales", y="Product", orientation="h",
            title="Top 10 Products", template="plotly_white"
        )
        st.plotly_chart(fig_prod, use_container_width=True)
    else:
        st.info("Product analysis unavailable (missing Product/Sales).")

# ---- Forecast (3M moving average) ----
with tab5:
    if "Date" in d.columns and "Sales" in d.columns:
        series = d.set_index("Date")["Sales"].resample("M").sum()
        ma3 = series.rolling(window=3).mean()

        fig_forecast = px.line(
            x=series.index, y=series.values,
            labels={"x": "Month", "y": "Sales"},
            title="🔮 Sales Forecast (3-Month Moving Average)",
            template="plotly_white"
        )
        fig_forecast.add_scatter(
            x=ma3.index, y=ma3.values,
            mode="lines", name="3M MA",
            line=dict(color="red", width=3, dash="dash")
        )
        st.plotly_chart(fig_forecast, use_container_width=True)
    else:
        st.info("Forecast unavailable (missing Date/Sales).")

# ---- Distribution ----
with tab6:
    if "Sales" in d.columns:
        fig_hist = px.histogram(d, x="Sales", nbins=50, title="Distribution of Sales per Transaction", template="plotly_white")
        st.plotly_chart(fig_hist, use_container_width=True)
    else:
        st.info("Sales histogram unavailable (missing Sales).")

    if "Profit" in d.columns:
        fig_box = px.box(d, y="Profit", title="Profit Distribution", template="plotly_white")
        st.plotly_chart(fig_box, use_container_width=True)
    else:
        st.info("Profit box plot unavailable (missing Profit).")

    # Scatter: build safely
    if all(col in d.columns for col in ["Sales", "Profit"]):
        hover_cols = [c for c in ["Product", "Region", "Sales Rep"] if c in d.columns]
        scatter_kwargs = {}
        if "Category" in d.columns:
            scatter_kwargs["color"] = "Category"
        if "Quantity" in d.columns:
            scatter_kwargs["size"] = "Quantity"
        fig_scatter = px.scatter(
            d, x="Sales", y="Profit",
            title="Sales vs Profit" + (" by Category" if "Category" in d.columns else ""),
            template="plotly_white", hover_data=hover_cols,
            **scatter_kwargs
        )
        st.plotly_chart(fig_scatter, use_container_width=True)
    else:
        st.info("Sales vs Profit scatter unavailable (missing Sales/Profit).")

# ======================================================
# Business Recommendations (Rule-based, Grouped by Area)
# ======================================================
st.markdown("## 💡 Business Recommendations")

rec_sections = {
    "💰 Profitability": [],
    "📦 Category Insights": [],
    "🌍 Regional Insights": [],
    "📅 Trend Analysis": []
}

# Profitability check
if total_sales and gross_margin_pct < 20:
    rec_sections["💰 Profitability"].append(
        "⚠️ Profit margins are low. Consider reducing costs or adjusting pricing strategy."
    )

# Category concentration
if "Category" in d.columns and "Sales" in d.columns and total_sales:
    cat_sales_share = d.groupby("Category")["Sales"].sum() / total_sales
    if not cat_sales_share.empty and cat_sales_share.max() > 0.5:
        rec_sections["📦 Category Insights"].append(
            "📦 One category contributes over 50% of sales. Diversify to reduce dependency."
        )

# Regional performance
if "Region" in d.columns and "Sales" in d.columns:
    reg_sales = d.groupby("Region")["Sales"].sum()
    if not reg_sales.empty and reg_sales.min() > 0 and reg_sales.max() > 2 * reg_sales.min():
        rec_sections["🌍 Regional Insights"].append(
            "🌍 Regional imbalance detected. Invest in marketing for low-performing regions."
        )

# Trend check - last 3 months sales
if "Month" in d.columns and "Sales" in d.columns:
    monthly = d.groupby("Month")["Sales"].sum().sort_index()
    if len(monthly) >= 3 and monthly.iloc[-3:].is_monotonic_decreasing:
        rec_sections["📅 Trend Analysis"].append(
            "📉 Sales have declined for 3 consecutive months. Consider promotions or campaigns."
        )

# Show recommendations grouped by section
for section, recs in rec_sections.items():
    if recs:
        st.subheader(section)
        for rec in recs:
            st.markdown(f"- {rec}")

# Default fallback if nothing triggered
if not any(rec_sections.values()):
    st.success("✅ Business performance looks stable. Keep monitoring trends and optimize gradually.")
