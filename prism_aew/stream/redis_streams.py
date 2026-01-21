from __future__ import annotations

import json
from typing import Union

import redis
from pydantic import BaseModel

from prism_aew.core.config import settings


# =========================
# Redis connection
# =========================

def get_redis() -> redis.Redis:
    """
    Returns a Redis client using the configured DSN.
    decode_responses=True ensures strings, not bytes.
    """
    return redis.Redis.from_url(
        settings.redis_dsn,
        decode_responses=True,
    )


# =========================
# Event publishing
# =========================

def publish_event(
    stream: str,
    envelope: Union[dict, BaseModel],
) -> None:
    """
    Publish an event to a Redis Stream.

    - Accepts either a Pydantic model or a raw dict
    - Ensures JSON-safe serialization (datetime, UUID, etc.)
    """
    r = get_redis()

    if isinstance(envelope, BaseModel):
        payload = envelope.model_dump(mode="json")
    else:
        payload = envelope

    r.xadd(
        stream,
        {"data": json.dumps(payload)},
    )


# =========================
# Event consumption
# =========================

def consume_events(
    stream: str,
    group: str,
    consumer: str,
    block_ms: int = 5000,
    count: int = 10,
):
    """
    Consume events from a Redis Stream using consumer groups.

    Returns:
        List of (stream, [(message_id, {field: value})])
    """
    r = get_redis()

    # Create consumer group if it does not exist
    try:
        r.xgroup_create(
            name=stream,
            groupname=group,
            id="0",
            mkstream=True,
        )
    except redis.exceptions.ResponseError:
        # Group already exists
        pass

    messages = r.xreadgroup(
        groupname=group,
        consumername=consumer,
        streams={stream: ">"},
        count=count,
        block=block_ms,
    )

    return messages


# =========================
# Acknowledgement
# =========================

def ack_event(
    stream: str,
    group: str,
    message_id: str,
) -> None:
    """
    Acknowledge successful processing of a message.
    """
    r = get_redis()
    r.xack(stream, group, message_id)
