from __future__ import annotations

import json
from uuid import UUID

from langdetect import detect  # lightweight
import numpy as np

from prism_aew.core.config import settings
from prism_aew.core.logging import configure_logging, log
from prism_aew.data.schemas import ArticleIngested, ArticleScored
from prism_aew.db.repo import upsert_article_scored
from prism_aew.ml.embedder import get_embedder
from prism_aew.ml.scoring import RiskScorer, DEFAULT_ANCHORS
from prism_aew.stream.envelopes import EventEnvelope
from prism_aew.stream.redis_streams import ack_event, consume_events, publish_event
from prism_aew.stream.topics import ARTICLES_INGESTED, ARTICLES_SCORED


GROUP = "nlp_workers"
CONSUMER = "nlp_worker_1"


def run() -> None:
    configure_logging(settings.log_level)

    embedder = get_embedder()
    scorer = RiskScorer(embedder=embedder, anchors=DEFAULT_ANCHORS)

    log.info("nlp_worker_start", group=GROUP, consumer=CONSUMER)

    while True:
        messages = consume_events(ARTICLES_INGESTED, group=GROUP, consumer=CONSUMER, block_ms=5000, count=10)
        if not messages:
            continue

        for _stream_name, entries in messages:
            for message_id, fields in entries:
                try:
                    raw = fields.get("data")
                    if not raw:
                        ack_event(ARTICLES_INGESTED, GROUP, message_id)
                        continue

                    env = EventEnvelope.model_validate(json.loads(raw))
                    payload = env.payload

                    ing = ArticleIngested.model_validate(payload)

                    text = (ing.title or "") + "\n" + (ing.body or "")
                    text = text.strip()

                    # lang detect (best effort)
                    lang = None
                    try:
                        lang = detect(text) if text else None
                    except Exception:
                        lang = None

                    # embed + score
                    emb = embedder.embed([text])[0]  # (d,)
                    scores = scorer.score(emb)

                    # write to DB
                    upsert_article_scored(
                        article_id=ing.article_id,
                        source=ing.source,
                        url=ing.url,
                        title=ing.title,
                        body=ing.body,
                        language=lang or ing.country,  # keep something; we'll refine later
                        country=ing.country,
                        published_at=ing.published_at,
                        embedding=emb,
                        scores=scores,
                    )

                    # emit ArticleScored
                    scored = ArticleScored(
                        article_id=ing.article_id,
                        embedding_dim=int(emb.shape[0]),
                        risk_env=float(scores["env"]),
                        risk_social=float(scores["social"]),
                        risk_reputation=float(scores["reputation"]),
                        risk_integrity=float(scores["integrity"]),
                    )

                    out_env = EventEnvelope(
                        event_type="article.scored",
                        trace_id=env.trace_id,
                        payload=scored.model_dump(mode="json"),
                    )
                    publish_event(ARTICLES_SCORED, out_env)

                    ack_event(ARTICLES_INGESTED, GROUP, message_id)
                    log.info("nlp_worker_processed", article_id=str(ing.article_id))
                except Exception as e:
                    log.exception("nlp_worker_error", error=str(e), message_id=message_id)
                    # do NOT ack on failure (so we can retry)


if __name__ == "__main__":
    run()
