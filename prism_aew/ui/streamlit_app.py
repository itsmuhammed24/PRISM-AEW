from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy import create_engine, text

from prism_aew.core.config import settings
from prism_aew.db.vector_search import similar_articles
from prism_aew.services.early_warning import run as run_early_warning
from prism_aew.services.explanation_agent import explain_alert

st.set_page_config(
    page_title="PRISM-AEW Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def get_engine():
    # Uses docker-internal hostname "postgres" via settings.postgres_dsn
    return create_engine(settings.postgres_dsn, pool_pre_ping=True)


def fetch_df(sql: str, params: dict | None = None) -> pd.DataFrame:
    eng = get_engine()
    with eng.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params or {})


def main():
    st.title("PRISM-AEW — Early Warning Dashboard")
    st.caption("Multilingual media → risk signals → early warning alerts (E&S / Reputation / Integrity).")

    st.markdown(
        """
        <style>
        .block-container { padding-top: 1.5rem; }
        .metric-card {
            background: linear-gradient(135deg, #0f172a 0%, #111827 100%);
            padding: 1rem 1.2rem;
            border-radius: 14px;
            border: 1px solid #1f2937;
            box-shadow: 0 10px 18px rgba(15, 23, 42, 0.15);
        }
        .metric-title { color: #93c5fd; font-size: 0.9rem; }
        .metric-value { color: #ffffff; font-size: 1.7rem; font-weight: 600; }
        .soft-card {
            background: #ffffff;
            padding: 1rem;
            border-radius: 12px;
            border: 1px solid #e5e7eb;
            box-shadow: 0 6px 12px rgba(15, 23, 42, 0.06);
        }
        .badge {
            display: inline-block;
            padding: 0.15rem 0.5rem;
            border-radius: 999px;
            background: #eff6ff;
            border: 1px solid #bfdbfe;
            color: #1d4ed8;
            font-size: 0.75rem;
            margin-right: 0.4rem;
        }
        .section-title {
            font-weight: 700;
            font-size: 1.1rem;
            margin-bottom: 0.5rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div>
          <span class="badge">pgvector</span>
          <span class="badge">early-warning</span>
          <span class="badge">explainable</span>
          <span class="badge">realtime</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # ---------------------------
    # Sidebar controls
    # ---------------------------
    st.sidebar.header("Demo guide")
    st.sidebar.markdown(
        """
        1. Open **Overview** to see high-risk articles  
        2. Check **Trends** for daily risk evolution  
        3. See **Alerts** (can be empty)  
        4. Use **Alert detail** to explain an alert  
        5. Try **Semantic search** to find similar articles  
        """
    )
    st.sidebar.divider()

    st.sidebar.header("Filters")

    # Countries list
    countries = fetch_df(
        """
        SELECT DISTINCT country
        FROM articles
        WHERE country IS NOT NULL
        ORDER BY country
        """
    )["country"].tolist()

    country = st.sidebar.selectbox("Country", options=countries if countries else ["N/A"])

    risk_type = st.sidebar.selectbox(
        "Risk type",
        options=["environment", "social", "reputation", "integrity"],
        index=0,
    )

    risk_col = {
        "environment": "risk_env",
        "social": "risk_social",
        "reputation": "risk_reputation",
        "integrity": "risk_integrity",
    }[risk_type]

    # Date bounds
    bounds = fetch_df(
        """
        SELECT
          MIN(published_at) AS min_dt,
          MAX(published_at) AS max_dt
        FROM articles
        WHERE published_at IS NOT NULL
        """
    )
    min_dt = bounds.iloc[0]["min_dt"]
    max_dt = bounds.iloc[0]["max_dt"]

    if pd.isna(min_dt) or pd.isna(max_dt):
        st.warning("No articles with published_at yet. Wait for ingestion cycles.")
        return

    date_range = st.sidebar.date_input(
        "Date range",
        value=(pd.to_datetime(min_dt).date(), pd.to_datetime(max_dt).date()),
        min_value=pd.to_datetime(min_dt).date(),
        max_value=pd.to_datetime(max_dt).date(),
    )
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_date, end_date = date_range
    else:
        start_date = pd.to_datetime(min_dt).date()
        end_date = pd.to_datetime(max_dt).date()

    with st.sidebar.expander("Demo tools"):
        if st.button("Refresh dashboard"):
            st.rerun()

        if st.button("Run early-warning job now"):
            with st.spinner("Running early-warning job..."):
                try:
                    run_early_warning()
                    st.success("Early-warning job completed.")
                except Exception as exc:
                    st.error(f"Early-warning failed: {exc}")

    # ---------------------------
    # KPIs
    # ---------------------------
    kpi = fetch_df(
        f"""
        SELECT
          COUNT(*) FILTER (WHERE country = :country) AS n_articles_country,
          AVG({risk_col}) FILTER (WHERE country = :country AND {risk_col} IS NOT NULL) AS avg_risk_country,
          COUNT(*) AS n_articles_total
        FROM articles
        """,
        {"country": country},
    ).iloc[0]

    alert_kpi = fetch_df(
        """
        SELECT COUNT(*) AS n_alerts
        FROM risk_alerts
        """
    ).iloc[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-title">Articles (selected country)</div>
            <div class="metric-value">{int(kpi["n_articles_country"] or 0)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    c2.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-title">Avg {risk_type} risk (selected country)</div>
            <div class="metric-value">{round(float(kpi["avg_risk_country"] or 0.0), 3)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    c3.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-title">Articles (total)</div>
            <div class="metric-value">{int(kpi["n_articles_total"] or 0)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    c4.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-title">Alerts (total)</div>
            <div class="metric-value">{int(alert_kpi["n_alerts"] or 0)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

    tabs = st.tabs(["Overview", "Trends", "Alerts", "Alert detail", "Semantic search"])

    # ---------------------------
    # Overview
    # ---------------------------
    with tabs[0]:
        st.markdown('<div class="section-title">Latest high-risk articles</div>', unsafe_allow_html=True)
        st.markdown('<div class="soft-card">', unsafe_allow_html=True)
        top_articles = fetch_df(
            f"""
            SELECT
              id::text AS article_id,
              published_at,
              title,
              url,
              {risk_col} AS risk_value
            FROM articles
            WHERE
              country = :country
              AND published_at IS NOT NULL
              AND published_at::date BETWEEN :start_date AND :end_date
              AND {risk_col} IS NOT NULL
            ORDER BY {risk_col} DESC
            LIMIT 10
            """,
            {"country": country, "start_date": start_date, "end_date": end_date},
        )

        if top_articles.empty:
            st.info("No scored articles for this filter yet.")
        else:
            top_articles["title"] = top_articles["title"].fillna("no title").str.slice(0, 120)
            top_articles = top_articles[
                ["published_at", "title", "url", "risk_value", "article_id"]
            ]
            st.dataframe(top_articles, width="stretch", hide_index=True, height=320)
        st.markdown("</div>", unsafe_allow_html=True)

    # ---------------------------
    # Trends
    # ---------------------------
    with tabs[1]:
        st.markdown('<div class="section-title">Daily risk trend (mean)</div>', unsafe_allow_html=True)

        trend = fetch_df(
            f"""
            SELECT
              date_trunc('day', published_at) AS day,
              AVG({risk_col}) AS avg_risk,
              COUNT(*) AS n_articles
            FROM articles
            WHERE
              country = :country
              AND published_at IS NOT NULL
              AND published_at::date BETWEEN :start_date AND :end_date
              AND {risk_col} IS NOT NULL
            GROUP BY day
            ORDER BY day
            """,
            {"country": country, "start_date": start_date, "end_date": end_date},
        )

        if trend.empty:
            st.info("No trend data yet for this selection.")
        else:
            fig = px.line(
                trend,
                x="day",
                y="avg_risk",
                hover_data=["n_articles"],
                markers=True,
            )
            fig.update_traces(line=dict(width=3))
            fig.update_layout(
                yaxis_title="Average risk",
                xaxis_title="Day",
                margin=dict(l=10, r=10, t=10, b=10),
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
            )
            st.plotly_chart(fig, use_container_width=True)
            st.caption("Mean risk score per day (with article volume).")

    # ---------------------------
    # Alerts
    # ---------------------------
    with tabs[2]:
        st.markdown('<div class="section-title">Risk alerts</div>', unsafe_allow_html=True)
        st.markdown('<div class="soft-card">', unsafe_allow_html=True)
        alerts = fetch_df(
            """
            SELECT
              id::text AS alert_id,
              created_at,
              country,
              risk_type,
              window_start,
              window_end,
              mean_value,
              z_score,
              threshold,
              article_count
            FROM risk_alerts
            ORDER BY created_at DESC
            LIMIT 200
            """
        )

        if alerts.empty:
            st.info("No alerts yet. (This is normal if the series is stable / thresholds are conservative.)")
        else:
            st.dataframe(alerts, width="stretch", hide_index=True, height=320)
            st.caption("Alerts are triggered by statistical anomalies over aggregated risk signals.")
        st.markdown("</div>", unsafe_allow_html=True)

    # ---------------------------
    # Alert detail
    # ---------------------------
    with tabs[3]:
        st.markdown('<div class="section-title">Explain an alert</div>', unsafe_allow_html=True)

        # load alert ids for dropdown
        alert_ids = fetch_df(
            "SELECT id::text AS alert_id FROM risk_alerts ORDER BY created_at DESC LIMIT 100"
        )["alert_id"].tolist()

        if not alert_ids:
            st.info("No alert to explain yet. Generate one (or lower thresholds) to demo explanations.")
        else:
            selected_alert_id = st.selectbox("Alert ID", options=alert_ids)

            if st.button("Generate explanation"):
                try:
                    explanation = explain_alert(selected_alert_id)
                    st.success("Explanation generated")

                    st.markdown("### Summary")
                    st.write(explanation.summary)

                    st.markdown("### Drivers (top articles)")
                    drivers_df = pd.DataFrame([d.model_dump() for d in explanation.drivers])
                    st.dataframe(drivers_df, width="stretch", hide_index=True, height=280)

                except Exception as e:
                    st.error(f"Failed to explain alert: {e}")

    # ---------------------------
    # Semantic search (pgvector)
    # ---------------------------
    with tabs[4]:
        st.markdown('<div class="section-title">Semantic similarity search (pgvector)</div>', unsafe_allow_html=True)

        st.markdown(
            """
            This view uses **pgvector KNN search** to retrieve articles
            semantically similar to a reference article.
            """
        )

        # Articles for dropdown
        articles_df = fetch_df(
            """
            SELECT
              id::text AS article_id,
              title,
              country
            FROM articles
            WHERE embedding IS NOT NULL
            ORDER BY published_at DESC
            LIMIT 200
            """
        )

        if articles_df.empty:
            st.info("No embedded articles available yet.")
            return

        articles_df["label"] = (
            articles_df["article_id"]
            + " — "
            + articles_df["title"].fillna("no title")
        )

        selected_label = st.selectbox(
            "Reference article",
            options=articles_df["label"].tolist(),
        )

        ref_article_id = articles_df.loc[
            articles_df["label"] == selected_label, "article_id"
        ].iloc[0]

        k = st.slider("Number of similar articles", min_value=3, max_value=30, value=10)

        if st.button("Run semantic search"):
            results = similar_articles(
                engine=get_engine(),
                reference_article_id=ref_article_id,
                limit=k,
                country=country,
            )

            if results.empty:
                st.warning("No similar articles found.")
            else:
                st.success(f"Found {len(results)} similar articles")

                st.dataframe(
                    results.sort_values("distance"),
                    width="stretch",
                    hide_index=True,
                    height=360,
                )

                st.caption(
                    "Lower distance = higher semantic similarity (pgvector <-> operator)."
                )


if __name__ == "__main__":
    main()
