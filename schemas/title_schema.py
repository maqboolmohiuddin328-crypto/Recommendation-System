from pydantic import BaseModel, UUID4
from typing import List, Optional
from datetime import datetime


class TitleAvailabilitySchema(BaseModel):
    id: UUID4
    platform: str
    countries: List[str] = []
    countries_code: List[str] = []
    is_available: bool
    deep_link: Optional[str]
    last_checked_at: Optional[datetime]

    @classmethod
    def get_fields(cls):
        fields_str = ""

        for field_name, field in cls.model_fields.items():
            fields_str += f"{field_name}, "

        return fields_str.rstrip(", ")


class TitleSchema(BaseModel):
    id: UUID4
    name: str
    synopsis: Optional[str]
    genres: List[str] = []
    reviews: Optional[float]
    popularity: float
    cast: List[str] = []
    keywords: List[str] = []
    release_year: Optional[int]
    poster_url: Optional[str]

    created_at: datetime

    availability: List[TitleAvailabilitySchema] = []

    @classmethod
    def get_fields(cls):
        fields_str = ""

        for field_name, field in cls.model_fields.items():
            if field_name == "availability":
                fields_str += (
                    f"availability:title_availability({TitleAvailabilitySchema.get_fields()})"
                )
            else:
                fields_str += f"{field_name}, "

        return fields_str.rstrip(", ")