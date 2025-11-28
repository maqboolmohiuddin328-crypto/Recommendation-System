from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Any, Dict, List
from datetime import datetime
from http import HTTPStatus


class APIResponseSchema(BaseModel):
    status: str = Field(..., description="HTTP status message")
    message: str = Field(..., description="A message describing the response")
    timestamp: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat(),
        description="Timestamp of the response",
    )
    data: Dict[str, Any] | List[Any] = Field(default_factory=dict)

    model_config = {
        "json_schema_extra": {
            "example": {
                "status": "success",
                "message": "Welcome to The Hub's Hybrid Recommendation System!",
                "timestamp": "2024-01-01T12:00:00Z",
                "data": {},
            }
        }
    }


class ResponseSchema(JSONResponse):
    def __init__(
        self,
        *,
        status_code: int = 200,
        message: str = "",
        data: Any = None,
        **kwargs: Any
    ):
        status_message = HTTPStatus(status_code).phrase

        if data is None:
            data = {}

        content = APIResponseSchema(
            status=status_message,
            message=message,
            data=data,
        ).model_dump(mode="json")

        super().__init__(content=content, status_code=status_code, **kwargs)
