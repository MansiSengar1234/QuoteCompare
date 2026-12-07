"""Health-check endpoint."""

from fastapi import APIRouter

router = APIRouter()


@router.get("/health", tags=["health"], summary="Check API health")
async def health_check() -> dict[str, str]:
    """Return a simple success response when the API is responding."""

    return {"status": "ok"}
