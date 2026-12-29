import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.app.app_health import app_health_router
from app.core.config.cloudinary_config import configure_cloudinary
from app.core.config.config import settings
from app.core.config.logging_config import logger
from app.modules.auth.router import auth_router
from app.modules.booking.router import booking_router
from app.modules.file.router import file_router
from app.modules.payments.router import payment_router
from app.modules.professional_applications.router import (
    professional_application_router,
)
from app.modules.professionals.router import prof_router
from app.modules.reviews.router import review_router
from app.modules.skills.router import skill_router
from app.modules.users.router import user_router


def startup_event():
    configure_cloudinary()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup code
    startup_event()
    yield


app = FastAPI(
    lifespan=lifespan,
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="API for Mistri Nepal",
    docs_url="/docs",
    redoc_url="/redocs",
    openapi_url="/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        content={"detail": str(exc), "status": status.HTTP_500_INTERNAL_SERVER_ERROR},
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )


@app.exception_handler(
    RequestValidationError,
)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    error_list = []
    for err in exc.errors():
        error_list.append(err["msg"])
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={
            "detail": error_list,
            "status": status.HTTP_400_BAD_REQUEST,
        },
    )


@app.middleware("http")
async def log_request_source(request: Request, call_next):
    start_time = time.time()

    # 1. Get Client IP (handles proxies via X-Forwarded-For first)
    forwarded_for = request.headers.get("x-forwarded-for")
    if forwarded_for:
        client_ip = forwarded_for.split(",")[0].strip()
    else:
        client_ip = request.client.host if request.client else "Unknown"

    # 2. Get Origin/Referer & User-Agent
    origin = (
        request.headers.get("origin")
        or request.headers.get("referer")
        or "Direct/No-Origin"
    )
    user_agent = request.headers.get("user-agent", "Unknown")

    # Process the actual request
    response = await call_next(request)

    process_time = (time.time() - start_time) * 1000

    # Log the details
    logger.info(
        f"{request.method} {request.url.path} | "
        f"Status: {response.status_code} | "
        f"IP: {client_ip} | "
        f"From: {origin} | "
        f"Agent: {user_agent} | "
        f"Time: {process_time:.2f}ms"
    )

    return response


@app.exception_handler(ResponseValidationError)
async def response_validation_exception_handler(
    request: Request, exc: ResponseValidationError
):
    error_list = []
    for err in exc.errors():
        error_list.append(err["msg"])
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "detail": error_list,
            "status": status.HTTP_500_INTERNAL_SERVER_ERROR,
        },
    )


app.include_router(
    app_health_router,
)
app.router.prefix = settings.API_VERSION_PREFIX
app.include_router(auth_router)
app.include_router(file_router)
app.include_router(professional_application_router)
app.include_router(skill_router)
app.include_router(user_router)
app.include_router(prof_router)
app.include_router(booking_router)
app.include_router(review_router)
app.include_router(payment_router)
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
