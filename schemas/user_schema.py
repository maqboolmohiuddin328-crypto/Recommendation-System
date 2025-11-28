from pydantic import BaseModel, UUID4
from typing import List, Optional
from datetime import datetime


class UserSchema(BaseModel):
    id: UUID4
    email: str
    country: Optional[str]
    created_at: datetime


class UserProfileSchema(BaseModel):
    id: UUID4
    name: str
    birth_year: Optional[int]

    preferred_genres: List[str] = []
    preferred_platforms: List[str] = []

    created_at: datetime
