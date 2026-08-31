from fastapi import APIRouter, HTTPException

from backend.schemas.recommendation import (
    RecommendationRequest,
    RecommendationResponse,
)
from backend.services.recommendation_service import get_recommendation


router = APIRouter(
    prefix="/api/recommendations",
    tags=["Recommendations"],
)


@router.post(
    "/",
    response_model=RecommendationResponse,
    summary="Generate vessel recommendation",
)
def create_recommendation(data: RecommendationRequest):

    try:
        result = get_recommendation(data)
        return {"result": result}

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception as e:
        print("RECOMMENDATION ERROR:", repr(e))
        raise HTTPException(status_code=500, detail=str(e))
