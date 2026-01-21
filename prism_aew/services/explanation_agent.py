from sqlalchemy import text

from prism_aew.db.session import get_session
from prism_aew.models.explanations import AlertExplanation, ArticleDriver


TOP_K = 5


def explain_alert(alert_id: str) -> AlertExplanation:
    session = get_session()

    # 1. Load alert
    alert = session.execute(
        text(
            """
            SELECT id, country, risk_type, window_start, window_end
            FROM risk_alerts
            WHERE id = :id
            """
        ),
        {"id": alert_id},
    ).fetchone()

    if alert is None:
        raise ValueError("Alert not found")

    # 2. Fetch top contributing articles
    articles = session.execute(
        text(
            """
            SELECT id, title, url, risk_env
            FROM articles
            WHERE
                country = :country
                AND published_at BETWEEN :ws AND :we
                AND risk_env IS NOT NULL
            ORDER BY risk_env DESC
            LIMIT :k
            """
        ),
        {
            "country": alert.country,
            "ws": alert.window_start,
            "we": alert.window_end,
            "k": TOP_K,
        },
    ).fetchall()

    drivers = [
        ArticleDriver(
            article_id=str(a.id),
            title=a.title,
            url=a.url,
            risk_value=float(a.risk_env),
        )
        for a in articles
    ]

    # 3. Human-readable summary (rule-based, explicable)
    summary = (
        f"A rise in {alert.risk_type} risk was detected in {alert.country} "
        f"based on an unusual concentration of high-risk media reports "
        f"during the monitored period."
    )

    return AlertExplanation(
        alert_id=str(alert.id),
        country=alert.country,
        risk_type=alert.risk_type,
        window_start=alert.window_start,
        window_end=alert.window_end,
        summary=summary,
        drivers=drivers,
    )

