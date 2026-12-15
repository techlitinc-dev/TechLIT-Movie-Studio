from fastapi import APIRouter, Depends, Request

from techlit_api.auth import get_actor, require_permission
from techlit_api.schemas import JobCreate, JobResponse
from techlit_api.services import JobService

router = APIRouter(prefix="/v1/jobs", tags=["jobs"])


def get_job_service(request: Request) -> JobService:
    return request.app.state.job_service


@router.post("", response_model=JobResponse, status_code=202)
async def create_job(
    payload: JobCreate,
    request: Request,
    _actor=Depends(require_permission("job:create")),
    service: JobService = Depends(get_job_service),
) -> dict[str, object]:
    record = service.submit(payload.model_dump(mode="json"))
    return record.response()


@router.get("/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: str,
    request: Request,
    _actor=Depends(get_actor),
    service: JobService = Depends(get_job_service),
) -> dict[str, object]:
    return service.get(job_id).response()
