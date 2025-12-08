from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi.exceptions import RequestValidationError
from dependencies.supabase import get_supabase_client
from schemas.response_schema import ResponseSchema
from fastapi.middleware.cors import CORSMiddleware
from dependencies.supabase import supabase_client
from fastapi import FastAPI, Request
from routes import router as routers
from supabase import acreate_client
from dotenv import load_dotenv
import logging, time, os, sys


load_dotenv()


sys.dont_write_bytecode = True
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("recommendation_system")


class RequestTimingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start_time = time.time()
        response = await call_next(request)
        duration = time.time() - start_time
        response.headers["X-Process-Time"] = str(duration)
        logger.info(f"{request.method} {request.url} completed in {duration:.4f}s")
        return response


async def lifespan(app: FastAPI):
    import dependencies.supabase as supa_module
    import dependencies.redis as redis_module

    supa_module.supabase_client = await acreate_client(
        os.getenv("SUPABASE_URL"), os.getenv("SUPABASE_KEY")
    )

    print("Supabase initialized:", supa_module.supabase_client is not None)
    
    # Initialize Redis
    await redis_module.init_redis()
    
    yield
    
    # Cleanup Redis on shutdown
    await redis_module.close_redis()


app = FastAPI(
    title="Hybrid Recommendation API",
    description="API layer for The Hub's hybrid recommendation engine",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"],
)
app.add_middleware(RequestTimingMiddleware)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    return ResponseSchema(message=exc.detail, status_code=exc.status_code, data={})


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return ResponseSchema(
        message="Validation error", status_code=422, data={"errors": exc.errors()}
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}")
    return ResponseSchema(message="Internal server error", status_code=500, data={})


app.debug = True

app.include_router(routers)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app:app", host="0.0.0.0", port=8000, log_level="info", reload=True)
