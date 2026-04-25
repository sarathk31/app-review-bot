import os
import pandas as pd
import streamlit as st
import plotly.express as px

# ---------------------------------------------------------------------------
# Page config — must be the first Streamlit call
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Blinkit App Review Dashboard",
    page_icon="🛒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Custom CSS for premium KPI cards
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
        /* Inter font */
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
        html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

        /* KPI card */
        .kpi-card {
            background: linear-gradient(135deg, #1e1e2e 0%, #2a2a40 100%);
            border: 1px solid #3a3a55;
            border-radius: 14px;
            padding: 20px 24px;
            text-align: center;
            box-shadow: 0 4px 20px rgba(0,0,0,0.3);
        }
        .kpi-label {
            color: #9999bb;
            font-size: 0.78rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            margin-bottom: 8px;
        }
        .kpi-value {
            color: #f0f0ff;
            font-size: 2.1rem;
            font-weight: 700;
            line-height: 1.1;
        }
        .kpi-sub {
            color: #7878aa;
            font-size: 0.75rem;
            margin-top: 4px;
        }

        /* Section header */
        .section-header {
            font-size: 1.05rem;
            font-weight: 600;
            color: #c8c8f0;
            margin: 8px 0 4px 0;
            letter-spacing: 0.02em;
        }

        /* Sidebar */
        section[data-testid="stSidebar"] {
            background: #13131f;
            border-right: 1px solid #2a2a40;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(SCRIPT_DIR, "data", "analyzed_reviews.csv")

CATEGORY_COLORS = {
    "App Issue":        "#ef4444",
    "Delivery Delay":   "#f97316",
    "Stock Issue":      "#eab308",
    "Pricing":          "#8b5cf6",
    "Customer Support": "#06b6d4",
    "Positive Feedback":"#22c55e",
    "Other":            "#6b7280",
}
SENTIMENT_COLORS = {
    "Positive": "#22c55e",
    "Negative": "#ef4444",
    "Neutral":  "#6b7280",
}

PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(color="#c8c8f0", family="Inter"),
    margin=dict(t=36, b=36, l=12, r=12),
)

# ---------------------------------------------------------------------------
# Data loading
# ---------------------------------------------------------------------------

@st.cache_data
def load_data(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["at"] = pd.to_datetime(df["at"], errors="coerce")
    df["date"] = df["at"].dt.date
    return df


# ---------------------------------------------------------------------------
# KPI helper
# ---------------------------------------------------------------------------

def kpi_card(label: str, value: str, sub: str = "") -> str:
    sub_html = f'<div class="kpi-sub">{sub}</div>' if sub else ""
    return f"""
    <div class="kpi-card">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}</div>
        {sub_html}
    </div>
    """


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

def main():
    # ── Header ──────────────────────────────────────────────────────────────
    st.markdown(
        "<h1 style='color:#f0f0ff; font-weight:700; margin-bottom:4px;'>🛒 Blinkit App Review Dashboard</h1>"
        "<p style='color:#6b6b9a; margin-top:0;'>Last 7 days · Google Play Store · <code>com.grofers.customerapp</code></p>",
        unsafe_allow_html=True,
    )
    st.divider()

    # ── File guard ──────────────────────────────────────────────────────────
    if not os.path.exists(DATA_PATH):
        st.error(
            "**analyzed_reviews.csv not found.**\n\n"
            "Please run the pipeline first:\n"
            "```\npython scraper.py\npython analyzer.py\n```",
            icon="🚨",
        )
        st.stop()

    df = load_data(DATA_PATH)

    if df.empty:
        st.warning("The CSV file is empty — no reviews to display.", icon="⚠️")
        st.stop()

    # ── Sidebar filters ──────────────────────────────────────────────────────
    with st.sidebar:
        st.markdown("### 🔍 Filters")
        all_categories = sorted(df["category"].dropna().unique().tolist())
        all_sentiments = sorted(df["sentiment"].dropna().unique().tolist())

        selected_categories = st.multiselect(
            "Category",
            options=all_categories,
            default=all_categories,
        )
        selected_sentiments = st.multiselect(
            "Sentiment",
            options=all_sentiments,
            default=all_sentiments,
        )
        st.divider()
        st.caption(f"Total rows loaded: **{len(df):,}**")

    # Apply filters to a separate frame used only for the review table
    filtered_df = df[
        df["category"].isin(selected_categories) &
        df["sentiment"].isin(selected_sentiments)
    ]

    # ── KPI Row ─────────────────────────────────────────────────────────────
    total_reviews = len(df)
    avg_rating = df["score"].mean()
    pct_negative = (df["sentiment"] == "Negative").sum() / total_reviews * 100
    most_common_issue = (
        df[df["category"] != "Positive Feedback"]["category"]
        .value_counts()
        .idxmax()
        if not df[df["category"] != "Positive Feedback"].empty
        else "N/A"
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(kpi_card("Total Reviews", f"{total_reviews:,}"), unsafe_allow_html=True)
    c2.markdown(kpi_card("Avg Rating", f"{avg_rating:.2f} ⭐", "out of 5.0"), unsafe_allow_html=True)
    c3.markdown(kpi_card("% Negative", f"{pct_negative:.1f}%", "of all reviews"), unsafe_allow_html=True)
    c4.markdown(kpi_card("Top Issue", most_common_issue, "most reported"), unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Charts row 1 ────────────────────────────────────────────────────────
    col_left, col_right = st.columns(2)

    with col_left:
        st.markdown('<div class="section-header">📊 Reviews by Category</div>', unsafe_allow_html=True)
        cat_counts = df["category"].value_counts().reset_index()
        cat_counts.columns = ["category", "count"]
        fig_bar = px.bar(
            cat_counts,
            x="count",
            y="category",
            orientation="h",
            color="category",
            color_discrete_map=CATEGORY_COLORS,
            text="count",
        )
        fig_bar.update_traces(textposition="outside", marker_line_width=0)
        fig_bar.update_layout(
            **PLOTLY_LAYOUT,
            showlegend=False,
            xaxis_title="",
            yaxis_title="",
            yaxis=dict(categoryorder="total ascending"),
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with col_right:
        st.markdown('<div class="section-header">🥧 Sentiment Distribution</div>', unsafe_allow_html=True)
        sent_counts = df["sentiment"].value_counts().reset_index()
        sent_counts.columns = ["sentiment", "count"]
        fig_pie = px.pie(
            sent_counts,
            names="sentiment",
            values="count",
            color="sentiment",
            color_discrete_map=SENTIMENT_COLORS,
            hole=0.45,
        )
        fig_pie.update_traces(textinfo="percent+label", pull=[0.03] * len(sent_counts))
        fig_pie.update_layout(**PLOTLY_LAYOUT, showlegend=True)
        st.plotly_chart(fig_pie, use_container_width=True)

    # ── Charts row 2 ────────────────────────────────────────────────────────
    col_left2, col_right2 = st.columns(2)

    with col_left2:
        st.markdown('<div class="section-header">📅 Daily Review Volume</div>', unsafe_allow_html=True)
        daily = df.groupby("date").size().reset_index(name="count")
        daily["date"] = pd.to_datetime(daily["date"])
        daily = daily.sort_values("date")
        fig_line = px.line(
            daily,
            x="date",
            y="count",
            markers=True,
            color_discrete_sequence=["#818cf8"],
        )
        fig_line.update_traces(line=dict(width=2.5), marker=dict(size=7))
        fig_line.update_layout(
            **PLOTLY_LAYOUT,
            xaxis_title="",
            yaxis_title="Reviews",
        )
        st.plotly_chart(fig_line, use_container_width=True)

    with col_right2:
        st.markdown('<div class="section-header">⭐ Avg Rating by Category</div>', unsafe_allow_html=True)
        avg_rating_cat = (
            df.groupby("category")["score"]
            .mean()
            .reset_index()
            .sort_values("score", ascending=True)
        )
        avg_rating_cat.columns = ["category", "avg_score"]
        fig_avg = px.bar(
            avg_rating_cat,
            x="avg_score",
            y="category",
            orientation="h",
            color="category",
            color_discrete_map=CATEGORY_COLORS,
            text=avg_rating_cat["avg_score"].apply(lambda x: f"{x:.2f}"),
        )
        fig_avg.update_traces(textposition="outside", marker_line_width=0)
        fig_avg.update_layout(
            **PLOTLY_LAYOUT,
            showlegend=False,
            xaxis_title="Average Rating",
            xaxis=dict(range=[0, 5.5]),
            yaxis_title="",
        )
        st.plotly_chart(fig_avg, use_container_width=True)

    # ── Review Table ─────────────────────────────────────────────────────────
    st.divider()
    st.markdown(
        f'<div class="section-header">📝 Review Detail Table '
        f'<span style="color:#6b6b9a; font-weight:400;">({len(filtered_df):,} reviews)</span></div>',
        unsafe_allow_html=True,
    )

    display_cols = ["content", "score", "category", "sentiment", "at"]
    available_cols = [c for c in display_cols if c in filtered_df.columns]

    st.dataframe(
        filtered_df[available_cols].sort_values("at", ascending=False).reset_index(drop=True),
        use_container_width=True,
        height=420,
        column_config={
            "content":   st.column_config.TextColumn("Review", width="large"),
            "score":     st.column_config.NumberColumn("Score", format="⭐ %d"),
            "category":  st.column_config.TextColumn("Category"),
            "sentiment": st.column_config.TextColumn("Sentiment"),
            "at":        st.column_config.DatetimeColumn("Date", format="DD MMM YYYY, hh:mm a"),
        },
    )

    # ── Footer ──────────────────────────────────────────────────────────────
    st.markdown(
        "<br><p style='text-align:center; color:#3a3a55; font-size:0.78rem;'>"
        "Blinkit App Review Bot · Powered by Gemini 1.5 Flash · Google Play Store</p>",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
