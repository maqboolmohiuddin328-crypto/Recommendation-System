from pydantic import BaseModel, UUID4
from datetime import datetime


class WatchlistSchema(BaseModel):
    id: UUID4
    title_id: UUID4
    timestamp: datetime
