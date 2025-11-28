from sqlalchemy import Column, String, Integer, ForeignKey
from sqlalchemy.orm import relationship, declarative_base
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.sql import text

from models.common_model import TimestampedModel

Base = declarative_base()


class User(Base, TimestampedModel):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))
    email = Column(String, unique=True, nullable=False)
    country = Column(String, nullable=True)

    profiles = relationship("UserProfile", back_populates="user", uselist=False)


class UserProfile(Base, TimestampedModel):
    __tablename__ = "user_profiles"

    id = Column(UUID(as_uuid=True), ForeignKey("users.id"), primary_key=True, nullable=False)
    name = Column(String, nullable=False)
    birth_year = Column(Integer, nullable=True)

    preferred_genres = Column(ARRAY(String), default=[])
    preferred_platforms = Column(ARRAY(String), default=[])

    user = relationship("User", back_populates="profiles", uselist=False)
