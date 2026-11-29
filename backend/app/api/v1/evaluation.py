from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import AppSettings, CurrentUserId
from app.evaluation.runner import run_evaluation_suite
from app.schemas.evaluation import EvaluationReportResponse

router = APIRouter(prefix="/evaluation", tags=["evaluation"])


@router.post("/run", response_model=EvaluationReportResponse)
async def run_evaluation(
    _user_id: CurrentUserId,
    settings: AppSettings,
) -> EvaluationReportResponse:
    return await run_evaluation_suite(settings)
