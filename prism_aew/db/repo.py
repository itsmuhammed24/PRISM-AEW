from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional
from uuid import UUID

import numpy as np
import psycopg

from prism_aew.core.config import settings


def _pg_dsn_psycopg() -> str:
    # psycopg uses "postgresql://"
    return (
        f"postgresql://{settings.postgres_user}:{settings.postgres_password}"
        f"@{settings.postgres_host}:{settings.postgres_port}/{settings.postgres_db}"
    )


def upsert_article_scored(
    *,
    article_id: UUID,
    source: str,
    url: Optional[str],
    title: Optional[str],
    body: str,
    language: Optional[str],
    country: Optional[str],
    published_at: Optional[datetime],
    embedding: np.ndarray,
    scores: Dict[str, float],
) -> None:
    emb_list = embedding.astype(float).tolist()
    with psycopg.connect(_pg_dsn_psycopg()) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO articles (
                    id, source, url, title, body, language, country, published_at,
                    risk_env, risk_social, risk_reputation, risk_integrity, embedding
                )
                VALUES (
                    %(id)s, %(source)s, %(url)s, %(title)s, %(body)s, %(language)s, %(country)s, %(published_at)s,
                    %(risk_env)s, %(risk_social)s, %(risk_reputation)s, %(risk_integrity)s, %(embedding)s
                )
                ON CONFLICT (id) DO UPDATE SET
                    source=EXCLUDED.source,
                    url=EXCLUDED.url,
                    title=EXCLUDED.title,
                    body=EXCLUDED.body,
                    language=EXCLUDED.language,
                    country=EXCLUDED.country,
                    published_at=EXCLUDED.published_at,
                    risk_env=EXCLUDED.risk_env,
                    risk_social=EXCLUDED.risk_social,
                    risk_reputation=EXCLUDED.risk_reputation,
                    risk_integrity=EXCLUDED.risk_integrity,
                    embedding=EXCLUDED.embedding
                ;
                """,
                {
                    "id": str(article_id),
                    "source": source,
                    "url": url,
                    "title": title,
                    "body": body,
                    "language": language,
                    "country": country,
                    "published_at": published_at,
                    "risk_env": scores.get("env"),
                    "risk_social": scores.get("social"),
                    "risk_reputation": scores.get("reputation"),
                    "risk_integrity": scores.get("integrity"),
                    # pgvector accepts string like '[1,2,3]'
                    "embedding": str(emb_list),
                },
            )
        conn.commit()
