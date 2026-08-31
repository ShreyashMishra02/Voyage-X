from pipeline.orchestrator import run_pipeline
from backend.schemas.recommendation import (
    RecommendationRequest,
    RecommendationResult,
)


def get_recommendation(data: RecommendationRequest) -> RecommendationResult:

    result = run_pipeline(
        origin_port=data.origin_port,
        destination_port=data.destination_port,
        cargo_type=data.cargo_type,
        cargo_quantity=data.cargo_quantity,
        shipping_window={
            "start": data.shipping_window.start,
            "end": data.shipping_window.end,
        },
        verbose=False,
    )

    return RecommendationResult.model_validate(
        result,
        from_attributes=True,
    )
