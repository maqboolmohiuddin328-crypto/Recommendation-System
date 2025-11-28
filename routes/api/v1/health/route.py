from fastapi import APIRouter, Depends
from schemas.response_schema import ResponseSchema
from dependencies.supabase import get_supabase_client
from supabase import AClient

router = APIRouter()


@router.get("/health")
async def health_check(supabase: AClient = Depends(get_supabase_client)):
    return ResponseSchema(
        message="Application is running",
        status_code=200,
        data={"supabase": "connected" if supabase else "not connected"},
    )
