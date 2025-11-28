from schemas.response_schema import ResponseSchema
from fastapi import APIRouter, Request

router = APIRouter()


@router.get("/")
async def home(request: Request):
    return ResponseSchema(
        message="Welcome to The Hub's Hybrid Recommendation System!", status_code=200
    )
