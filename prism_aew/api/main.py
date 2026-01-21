from fastapi import FastAPI
from prism_aew.core.config import settings
from prism_aew.core.logging import configure_logging, log

from prism_aew.stream.redis_streams import publish_event
from prism_aew.stream.envelopes import EventEnvelope
from prism_aew.stream.topics import ARTICLES_INGESTED

app = FastAPI(title="PRISM-AEW API", version="0.1.0")


@app.on_event("startup")
def _startup() -> None:
    configure_logging(settings.log_level)
    log.info("api_startup", env=settings.env)


@app.get("/health")
def health():
    return {"status": "ok", "service": "prism-aew-api"}



@app.post("/debug/publish")
def debug_publish():
    env = EventEnvelope(
        event_type="debug.event",
        payload={"from": "api"},
    )
    publish_event(ARTICLES_INGESTED, env)
    return {"status": "published"}
