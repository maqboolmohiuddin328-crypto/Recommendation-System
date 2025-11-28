from dependencies.supabase import get_supabase_client
from utils.model_mapper import map_supabase_to_model
from schemas.response_schema import ResponseSchema
from schemas.watch_schema import WatchlistSchema
from fastapi import APIRouter, Depends, Query
from models.watch_model import Watchlist
from supabase import AClient
from typing import List


router = APIRouter(prefix="/watchlist", tags=["Watchlist"])


@router.get("/{profile_id}")
async def get_watchlist(
    profile_id: str,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    supabase: AClient = Depends(get_supabase_client)
):
    """Return all watchlist items for a profile."""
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
            map_supabase_to_model(row, Watchlist, WatchlistSchema).model_dump(mode="json")
            for row in rows
        ]

        return ResponseSchema(
            message="Watchlist fetched successfully",
            status_code=200,
            data={
                "items": items,
                "page": page,
                "total_items": total_items,
                "total_pages": total_pages,
            },
        )

    except Exception as e:
        return ResponseSchema(status_code=500, message=str(e))


@router.post("/add")
async def add_to_watchlist(
    profile_id: str, title_id: str, supabase: AClient = Depends(get_supabase_client)
):
    """Add a movie to watchlist."""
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
        item = map_supabase_to_model(row, Watchlist, WatchlistSchema).model_dump(mode="json")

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
    """Logically remove a movie from watchlist (status = 'removed')."""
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
        item = map_supabase_to_model(row, Watchlist, WatchlistSchema).model_dump(mode="json")

        return ResponseSchema(
            message="Item removed from watchlist",
            status_code=200,
            data=item,
        )

    except Exception as e:
        return ResponseSchema(status_code=500, message=str(e))
