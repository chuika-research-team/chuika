from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from src.backend.api.errors import APIError, api_error_handler
from src.backend.api.matches import router as matches_router
from src.backend.database.session import database
from src.backend.database.session import database
from src.backend.services import FootballDataClient, MatchSyncService


@asynccontextmanager
async def lifespan(app: FastAPI):
    await database.create_tables()
    client = FootballDataClient()
    sync_service = MatchSyncService(client)
    try:
        async with database.session() as session:
            count = await sync_service.sync_matches(session)
            print(f"Обработано матчей: {count}")
        yield
    finally:
        await database.close()


app = FastAPI(
    title="Chuika's API",
    description="Каркас API для расписания и прогнозов футбольных матчей.",
    version="0.1.0",
    lifespan=lifespan,
)


@app.exception_handler(APIError)
async def handle_api_error(request: Request, exc: APIError):
    return await api_error_handler(request, exc)


@app.exception_handler(RequestValidationError)
async def handle_validation_error(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    if any(
        "from" in error.get("loc", ()) or "until" in error.get("loc", ())
        for error in errors
    ):
        return JSONResponse(
            status_code=400,
            content={
                "code": "INVALID_DATE_FORMAT",
                "message": "Dates must use ISO 8601 format YYYY-MM-DD.",
            },
        )
    return JSONResponse(status_code=422, content={"detail": errors})


app.include_router(matches_router, prefix="/v1")


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok"}
