from datetime import datetime
from typing import List

from pydantic import BaseModel


class ArticleDriver(BaseModel):
    article_id: str
    title: str | None
    url: str | None
    risk_value: float


class AlertExplanation(BaseModel):
    alert_id: str
    country: str
    risk_type: str
    window_start: datetime
    window_end: datetime
    summary: str
    drivers: List[ArticleDriver]

