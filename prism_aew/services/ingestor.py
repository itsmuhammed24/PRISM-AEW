from __future__ import annotations

import time
import logging
from uuid import uuid4
from typing import List

from dateutil import parser as dateparser

from prism_aew.core.config import settings
from prism_aew.data.gdelt_client import GDELTClient
from prism_aew.data.schemas import ArticleIngested
from prism_aew.stream.envelopes import EventEnvelope
from prism_aew.stream.redis_streams import publish_event
from prism_aew.stream.topics import ARTICLES_INGESTED

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


def normalize_gdelt_query(raw_query: str) -> str:
    """
    GDELT requires OR queries to be wrapped in parentheses.
    We enforce this defensively to avoid upstream failures.
    """
    q = raw_query.strip()

    if " OR " in q and not q.startswith("("):
        q = f"({q})"

    return q


def run() -> None:
    client = GDELTClient()
    poll_s = settings.ingestor_poll_seconds

    logger.info(
        "ingestor_start",
        extra={
            "poll_seconds": poll_s,
            "raw_query": settings.gdelt_query,
        },
    )

    while True:
        try:
            raw_query = settings.gdelt_query
            query = normalize_gdelt_query(raw_query)

            logger.info(
                "gdelt_query_final",
                extra={
                    "raw_query": raw_query,
                    "final_query": query,
                },
            )

            articles: List[dict] = client.fetch(
                query=query,
                mode="ArtList",
                maxrecords=settings.gdelt_max_records,
                fmt="json",
            )

            logger.info(
                "gdelt_fetch",
                extra={"count": len(articles)},
            )

            for a in articles:
                msg = ArticleIngested(
                    article_id=uuid4(),
                    source="gdelt",
                    url=a.get("url"),
                    title=a.get("title") or "",
                    body=a.get("content") or "",
                    country=a.get("sourcecountry"),
                    published_at=(
                        dateparser.parse(a["seendate"])
                        if a.get("seendate")
                        else None
                    ),
                )

                env = EventEnvelope(
                    event_type="article.ingested",
                    payload=msg.model_dump(mode="json"),
                )

                publish_event(ARTICLES_INGESTED, env)

            logger.info("ingestor_cycle_done")

        except Exception as e:
            logger.exception(
                "ingestor_cycle_error",
                extra={"exception": str(e)},
            )

        time.sleep(poll_s)


if __name__ == "__main__":
    run()
