from schemas.title_schema import TitleSchema, TitleAvailabilitySchema
from models.title_model import Title, TitleAvailability
from dependencies.supabase import get_supabase_client
from utils.model_mapper import map_supabase_to_model
from schemas.response_schema import ResponseSchema
from fastapi import APIRouter, Depends, Query
from supabase import AClient
from typing import List

router = APIRouter(prefix="/titles", tags=["Titles"])


@router.get("/")
async def get_all_titles(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    supabase: AClient = Depends(get_supabase_client),
):
    """Fetch all titles."""
    try:
        offset = (page - 1) * limit

        resp = await (
            supabase.table("titles")
            .select(TitleSchema.get_fields())
            .order("created_at", desc=True)
            .range(offset, offset + limit - 1)
            .execute()
        )
        rows: List[dict] = resp.data or []

        if not rows:
            return ResponseSchema(message="No titles found", status_code=404)

        count_resp = (
            await supabase.table("titles").select("*id", count="exact", head=True).execute()
        )
        total_items = count_resp.count or 0
        total_pages = (total_items + limit - 1) // limit

        # result = [
        #     map_supabase_to_model(row, Title, TitleSchema).model_dump(mode="json")
        #     for row in rows
        # ]

        return ResponseSchema(
            message="Titles fetched successfully",
            status_code=200,
            data={
                "items": rows,
                "page": page,
                "total_items": total_items,
                "total_pages": total_pages,
            },
        )

    except Exception as e:
        return ResponseSchema(status_code=500, message=str(e))


@router.get("/{title_id}")
async def get_title_by_id(
    title_id: str, supabase: AClient = Depends(get_supabase_client)
):
    try:
        title_resp = (
            await supabase.table("titles")
            .select("*")
            .eq("id", title_id)
            .single()
            .execute()
        )
        title_row = title_resp.data

        if not title_row:
            return ResponseSchema(status_code=404, message="Title not found")

        title_obj = map_supabase_to_model(title_row, Title, TitleSchema)

        avail_resp = (
            await supabase.table("title_availability")
            .select("*")
            .eq("title_id", title_id)
            .execute()
        )
        availability_rows = avail_resp.data

        availability_objects = [
            map_supabase_to_model(
                row, TitleAvailability, TitleAvailabilitySchema
            ).model_dump(mode="json")
            for row in availability_rows
        ]

        final = title_obj.model_dump(mode="json")
        final["availability"] = availability_objects

        return ResponseSchema(
            message="Title fetched successfully",
            status_code=200,
            data=final,
        )

    except Exception as e:
        return ResponseSchema(status_code=500, message=str(e))


@router.get("/{title_id}/availability")
async def get_availability(
    title_id: str, supabase: AClient = Depends(get_supabase_client)
):
    """Return all platform availability for a title using ORM model + Pydantic schema."""
    try:
        resp = (
            await supabase.table("title_availability")
            .select("*")
            .eq("title_id", title_id)
            .execute()
        )

        availability_rows: List[dict] = resp.data

        if not availability_rows:
            return ResponseSchema(
                status_code=404,
                message="No availability found for this title",
            )

        availability_objects = [
            map_supabase_to_model(
                row, TitleAvailability, TitleAvailabilitySchema
            ).model_dump(mode="json")
            for row in availability_rows
        ]

        return ResponseSchema(
            message="Availability fetched successfully",
            status_code=200,
            data=availability_objects,
        )

    except Exception as e:
        return ResponseSchema(status_code=500, message=str(e))
