from schemas.user_event_schema import UserEventSchema
from dependencies.supabase import get_supabase_client
from utils.model_mapper import map_supabase_to_model
from schemas.response_schema import ResponseSchema
from fastapi import APIRouter, Depends, Query
from models.user_event_model import UserEvent
from supabase import AClient
from typing import List


router = APIRouter(prefix="/events", tags=["User Events"])


@router.post("/")
async def create_event(
    event: UserEventSchema, supabase: AClient = Depends(get_supabase_client)
):
    """Store any user interaction event."""
    try:
        payload = event.model_dump(mode="json")

        resp = await supabase.table("user_events").insert(payload).execute()

        if not resp.data:
            return ResponseSchema(
                status_code=500,
                message="Failed to store event",
            )

        event_obj = map_supabase_to_model(resp.data[0], UserEvent, UserEventSchema)

        return ResponseSchema(
            message="Event logged successfully",
            status_code=201,
            data=event_obj.model_dump(mode="json"),
        )

    except Exception as e:
        return ResponseSchema(status_code=500, message=str(e))


@router.get("/{profile_id}")
async def get_events(
    profile_id: str,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    supabase: AClient = Depends(get_supabase_client)
):
    """Fetch all user events for a profile."""
    try:
        offset = (page - 1) * limit

        resp = (
            await supabase.table("user_events")
            .select("*")
            .eq("profile_id", profile_id)
            .order("event_timestamp", desc=True)
            .range(offset, offset + limit - 1)
            .execute()
        )
        rows: List[dict] = resp.data

        if not rows:
            return ResponseSchema(
                status_code=404,
                message="No events found for this profile",
            )
        
        total_resp = (
            await supabase.table("user_events")
            .select("*", count="exact")
            .eq("profile_id", profile_id)
            .execute()
        )
        total_items = total_resp.count or 0
        total_pages = (total_items + limit - 1) // limit

        event_objects = [
            map_supabase_to_model(row, UserEvent, UserEventSchema).model_dump(mode="json")
            for row in rows
        ]

        return ResponseSchema(
            message="Events fetched successfully",
            status_code=200,
            data={
                "items": event_objects,
                "page": page,
                "total_items": total_items,
                "total_pages": total_pages,
            },
        )

    except Exception as e:
        return ResponseSchema(status_code=500, message=str(e))
