from sqlalchemy import (
    Column,
    String,
    Integer,
    Boolean,
    ForeignKey,
    JSON,
    Float,
    DateTime,
    Text,
)
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.sql import func
import uuid

from models.common_model import TimestampedModel

Base = declarative_base()


class Title(Base, TimestampedModel):
    __tablename__ = "titles"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String, nullable=False)
    synopsis = Column(Text)
    genres = Column(ARRAY(String), default=[])
    reviews = Column(Float, default=0.0, nullable=True)
    popularity = Column(Float, default=0.0)
    cast = Column(ARRAY(String), default=[])
    keywords = Column(ARRAY(String), default=[])
    release_year = Column(Integer)
    poster_url = Column(String)

    availability = relationship("TitleAvailability", back_populates="title")


class TitleAvailability(Base, TimestampedModel):
    __tablename__ = "title_availability"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title_id = Column(UUID(as_uuid=True), ForeignKey("titles.id"), nullable=False)
    platform = Column(String, nullable=False)
    countries = Column(ARRAY(String), nullable=False)
    countries_code = Column(ARRAY(String), nullable=False)
    is_available = Column(Boolean, nullable=False, default=True)
    deep_link = Column(String)
    last_checked_at = Column(DateTime(timezone=True), server_default=func.now())

    title = relationship("Title", back_populates="availability")
