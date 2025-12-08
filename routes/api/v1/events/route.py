from schemas.user_event_schema import UserEventSchema
from dependencies.supabase import get_supabase_client
from utils.model_mapper import map_supabase_to_model
from schemas.response_schema import ResponseSchema
from utils.cache import generate_cache_key
from dependencies.redis import get_cache, set_cache, delete_cache_pattern
from fastapi import APIRouter, Depends, Query
from models.user_event_model import UserEvent
from supabase import AClient
from typing import List
import json


router = APIRouter(prefix="/events", tags=["User Events"])


@router.post("/")
async def create_event(
    event: UserEventSchema, supabase: AClient = Depends(get_supabase_client)
):
    """Store any user interaction event. Invalidates relevant caches."""
    try:
        payload = event.model_dump(mode="json")

        resp = await supabase.table("user_events").insert(payload).execute()

        if not resp.data:
            return ResponseSchema(
                status_code=500,
                message="Failed to store event",
            )

        event_obj = map_supabase_to_model(resp.data[0], UserEvent, UserEventSchema)
        
        # Invalidate relevant caches when a new event is created
        profile_id = payload.get("profile_id")
        if profile_id:
            # Invalidate recommendations cache for this profile
            await delete_cache_pattern(f"recommendations:{profile_id}*")
            # Invalidate events cache for this profile
            await delete_cache_pattern(f"events:{profile_id}*")
            print(f"🗑️  Invalidated cache for profile {profile_id} due to new event")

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
    """Fetch all user events for a profile. Cached for 3 minutes."""
    
    # Generate cache key
    cache_key = generate_cache_key("events", profile_id, page=page, limit=limit)
    
    # Try to get from cache
    cached_data = await get_cache(cache_key)
    if cached_data:
        try:
            cached_response = json.loads(cached_data)
            print(f"✅ Cache hit for {cache_key}")
            return ResponseSchema(
                status_code=cached_response["status_code"],
                message=cached_response["message"],
                data=cached_response["data"],
            )
        except json.JSONDecodeError:
            pass
    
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

        resp_data = {
            "items": event_objects,
            "page": page,
            "total_items": total_items,
            "total_pages": total_pages,
        }

        response = ResponseSchema(
            message="Events fetched successfully",
            status_code=200,
            data=resp_data,
        )
        
        # Cache the successful response for 3 minutes (shorter due to frequent updates)
        try:
            cache_value = json.dumps({
                "status_code": 200,
                "message": "Events fetched successfully",
                "data": resp_data
            })
            await set_cache(cache_key, cache_value, expire=180)
            print(f"💾 Cached response for {cache_key}")
        except Exception as cache_error:
            print(f"Failed to cache: {cache_error}")
        
        return response

    except Exception as e:
        return ResponseSchema(status_code=500, message=str(e))
