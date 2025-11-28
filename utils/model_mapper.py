from typing import Type, Any, Dict
from pydantic import BaseModel
from sqlalchemy.orm import DeclarativeMeta


def map_supabase_to_model(
    row: Dict[str, Any],
    orm_model: DeclarativeMeta,
    schema_model: Type[BaseModel]
):
    """
    Maps a Supabase row (dict) to:
    1. ORM model class structure (fields that exist)
    2. Pydantic schema for final output
    """

    mapped = {}

    for column in orm_model.__table__.columns:
        key = column.name
        mapped[key] = row.get(key)

    obj = schema_model(**mapped)

    return obj
