from dependencies.supabase import get_supabase_client
from utils.model_mapper import map_supabase_to_model
from schemas.response_schema import ResponseSchema
from schemas.watch_schema import WatchlistSchema
from utils.cache import generate_cache_key
from dependencies.redis import get_cache, set_cache, delete_cache_pattern
from fastapi import APIRouter, Depends, Query
from models.watch_model import Watchlist
from supabase import AClient
from typing import List
import json


router = APIRouter(prefix="/watchlist", tags=["Watchlist"])


@router.get("/{profile_id}")
async def get_watchlist(
    profile_id: str,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    supabase: AClient = Depends(get_supabase_client),
):
    """Return all watchlist items for a profile. Cached for 5 minutes."""

    # Generate cache key
    cache_key = generate_cache_key("watchlist", profile_id, page=page, limit=limit)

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
            await supabase.table("watchlists")
            .select("*")
            .eq("profile_id", profile_id)
            .range(offset, offset + limit - 1)
            .execute()
        )
        rows: List[dict] = resp.data or []

        if not rows:
            return ResponseSchema(
                status_code=404,
                message="No watchlist items found for this profile",
            )

        total_resp = (
            await supabase.table("watchlists")
            .select("*", count="exact")
            .eq("profile_id", profile_id)
            .execute()
        )
        total_items = total_resp.count or 0
        total_pages = (total_items + limit - 1) // limit

        items = [
            map_supabase_to_model(row, Watchlist, WatchlistSchema).model_dump(
                mode="json"
            )
            for row in rows
        ]

        resp_data = {
            "items": items,
            "page": page,
            "total_items": total_items,
            "total_pages": total_pages,
        }

        response = ResponseSchema(
            message="Watchlist fetched successfully",
            status_code=200,
            data=resp_data,
        )

        # Cache the successful response for 5 minutes
        try:
            cache_value = json.dumps({
                "status_code": 200,
                "message": "watchlist fetched successfully",
                "data": resp_data
            })
            await set_cache(cache_key, cache_value, expire=300)
            print(f"💾 Cached response for {cache_key}")
        except Exception as cache_error:
            print(f"Failed to cache: {cache_error}")

        return response

    except Exception as e:
        return ResponseSchema(status_code=500, message=str(e))


@router.post("/add")
async def add_to_watchlist(
    profile_id: str, title_id: str, supabase: AClient = Depends(get_supabase_client)
):
    """Add a movie to watchlist. Invalidates cache for this profile."""
    try:
        payload = {
            "profile_id": profile_id,
            "title_id": title_id,
            "status": "added",
        }

        resp = await supabase.table("watchlists").insert(payload).execute()

        if not resp.data:
            return ResponseSchema(
                status_code=500,
                message="Failed to add item to watchlist",
            )

        row = resp.data[0]
        item = map_supabase_to_model(row, Watchlist, WatchlistSchema).model_dump(
            mode="json"
        )

        # Invalidate cache for this profile's watchlist
        await delete_cache_pattern(f"watchlist:{profile_id}*")
        print(f"🗑️  Invalidated cache for profile {profile_id}")

        return ResponseSchema(
            message="Item added to watchlist",
            status_code=201,
            data=item,
        )

    except Exception as e:
        return ResponseSchema(status_code=500, message=str(e))


@router.post("/remove")
async def remove_from_watchlist(
    profile_id: str, title_id: str, supabase: AClient = Depends(get_supabase_client)
):
    """Logically remove a movie from watchlist (status = 'removed'). Invalidates cache."""
    try:
        resp = (
            await supabase.table("watchlists")
            .update({"status": "removed"})
            .eq("profile_id", profile_id)
            .eq("title_id", title_id)
            .execute()
        )

        if not resp.data:
            return ResponseSchema(
                status_code=404,
                message="Watchlist item not found for this profile and title",
            )

        row = resp.data[0]
        item = map_supabase_to_model(row, Watchlist, WatchlistSchema).model_dump(
            mode="json"
        )

        # Invalidate cache for this profile's watchlist
        await delete_cache_pattern(f"watchlist:{profile_id}*")
        print(f"🗑️  Invalidated cache for profile {profile_id}")

        return ResponseSchema(
            message="Item removed from watchlist",
            status_code=200,
            data=item,
        )

    except Exception as e:
        return ResponseSchema(status_code=500, message=str(e))
