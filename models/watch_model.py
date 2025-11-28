from sqlalchemy import Column, String, ForeignKey, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base
from datetime import datetime
import uuid

from models.common_model import TimestampedModel

Base = declarative_base()


class Watchlist(Base, TimestampedModel):
    __tablename__ = "watchlists"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    profile_id = Column(
        UUID(as_uuid=True), ForeignKey("user_profiles.id"), nullable=False
    )
    title_id = Column(UUID(as_uuid=True), ForeignKey("titles.id"), nullable=False)

    status = Column(String, nullable=False, default="added")
    timestamp = Column(DateTime, nullable=False, default=datetime.now)
