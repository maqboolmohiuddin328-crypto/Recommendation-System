from sqlalchemy import Column, String, Integer, DateTime, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base
from sqlalchemy.sql import func
import uuid

Base = declarative_base()


class UserEvent(Base):
    __tablename__ = "user_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    profile_id = Column(
        UUID(as_uuid=True), ForeignKey("user_profiles.id"), nullable=False
    )
    title_id = Column(UUID(as_uuid=True), ForeignKey("titles.id"), nullable=True)

    event_type = Column(String)
    source = Column(String)
    platform = Column(String)

    event_timestamp = Column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    extra_metadata = Column("metadata", JSON, nullable=True)
