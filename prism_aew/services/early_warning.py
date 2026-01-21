import uuid
import numpy as np
from sqlalchemy import text

from prism_aew.db.session import get_session
from prism_aew.stream.redis_streams import publish_event
from prism_aew.events.types import RISK_ALERT_TRIGGERED


Z_THRESHOLD = 0.5
WINDOW_DAYS = 7
MIN_ARTICLES = 5


def run():
    session = get_session()

    query = text("""
    SELECT
        country,
        date_trunc('day', published_at) AS day,
        AVG(risk_env) AS value,
        COUNT(*) AS n_articles
    FROM articles
    WHERE published_at IS NOT NULL
      AND country IS NOT NULL
      AND risk_env IS NOT NULL
    GROUP BY country, day
    ORDER BY country, day
    """)

    rows = session.execute(query).fetchall()

    series_by_country = {}
    for r in rows:
        series_by_country.setdefault(r.country, []).append(r)

    for country, series in series_by_country.items():
        if len(series) < WINDOW_DAYS + 1:
            continue

        values = np.array([r.value for r in series])
        counts = np.array([r.n_articles for r in series])

        rolling = values[-WINDOW_DAYS-1:-1]
        current_value = values[-1]
        current_count = counts[-1]

        mean = rolling.mean()
        std = rolling.std()

        if std == 0 or current_count < MIN_ARTICLES:
            continue

        z_score = (current_value - mean) / std

        if z_score >= Z_THRESHOLD:
            alert_id = uuid.uuid4()

            session.execute(
                text("""
                INSERT INTO risk_alerts (
                    id,
                    country,
                    risk_type,
                    window_start,
                    window_end,
                    mean_value,
                    z_score,
                    threshold,
                    article_count
                )
                VALUES (
                    :id,
                    :country,
                    :risk_type,
                    :ws,
                    :we,
                    :mean,
                    :z,
                    :th,
                    :count
                )
                """),
                {
                    "id": alert_id,
                    "country": country,
                    "risk_type": "environment",
                    "ws": series[-WINDOW_DAYS].day,
                    "we": series[-1].day,
                    "mean": current_value,
                    "z": z_score,
                    "th": Z_THRESHOLD,
                    "count": int(current_count),
                }
            )

            publish_event(
                RISK_ALERT_TRIGGERED,
                {
                    "alert_id": str(alert_id),
                    "country": country,
                    "risk_type": "environment",
                    "z_score": float(z_score),
                    "value": float(current_value),
                }
            )

            print(f"[ALERT] {country} env risk z={z_score:.2f}")

    session.commit()


if __name__ == "__main__":
    run()
