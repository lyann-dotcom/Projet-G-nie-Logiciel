from fastapi import APIRouter

router = APIRouter(tags=["Santé"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
