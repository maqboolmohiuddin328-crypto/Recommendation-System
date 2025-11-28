from .api.v1.home.route import router as home_router
from .api.v1 import routers as api_routers
from fastapi import APIRouter

router = APIRouter()

router.include_router(home_router)

for r in api_routers:
    router.include_router(r, prefix="/api/v1")
