from __future__ import annotations

import pandas as pd
from sqlalchemy import text
from sqlalchemy.engine import Engine


def similar_articles(
    engine: Engine,
    reference_article_id: str,
    limit: int = 10,
    country: str | None = None,
):
    """
    Return articles semantically similar to a reference article using pgvector.
    """
    sql = """
    WITH ref AS (
        SELECT embedding
        FROM articles
        WHERE id = :ref_id
        AND embedding IS NOT NULL
    )
    SELECT
        a.id::text AS article_id,
        a.published_at,
        a.title,
        a.url,
        a.country,
        a.risk_env,
        a.risk_social,
        a.risk_reputation,
        a.risk_integrity,
        a.embedding <-> (SELECT embedding FROM ref) AS distance
    FROM articles a
    WHERE
        a.embedding IS NOT NULL
        AND a.id != :ref_id
        {country_filter}
    ORDER BY distance ASC
    LIMIT :limit
    """

    if country:
        sql = sql.replace("{country_filter}", "AND a.country = :country")
        params = {
            "ref_id": reference_article_id,
            "limit": limit,
            "country": country,
        }
    else:
        sql = sql.replace("{country_filter}", "")
        params = {
            "ref_id": reference_article_id,
            "limit": limit,
        }

    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)

