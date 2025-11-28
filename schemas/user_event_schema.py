from pydantic import BaseModel, UUID4, Field
from typing import Optional, Dict
from datetime import datetime


class UserEventSchema(BaseModel):
    id: UUID4
    
    profile_id: UUID4
    title_id: Optional[UUID4]

    event_type: Optional[str]
    source: Optional[str]
    platform: Optional[str]

    event_timestamp: datetime
    metadata: Optional[Dict] = Field(alias="metadata", default_factory=dict)
