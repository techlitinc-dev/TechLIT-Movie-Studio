import base64
import binascii

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse

from techlit_api.auth import require_permission
from techlit_api.schemas import ArtifactUploadRequest
from techlit_api.services import ArtifactService
from techlit_common.policy import PolicyError

router = APIRouter(prefix="/v1/artifacts", tags=["artifacts"])


def get_artifact_service(request: Request) -> ArtifactService:
    return request.app.state.artifact_service


@router.post("", status_code=201)
async def upload_artifact(
    payload: ArtifactUploadRequest,
    request: Request,
    _actor=Depends(require_permission("artifact:create")),
    service: ArtifactService = Depends(get_artifact_service),
) -> dict[str, object]:
    try:
        content = base64.b64decode(payload.content_base64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise PolicyError("Artifact content_base64 is invalid.") from exc

    record = service.commit(
        filename=payload.filename,
        content_type=payload.content_type,
        content=content,
        expected_sha256=payload.sha256,
    )
    token = next(
        token for token, artifact_id in service.download_tokens.items() if artifact_id == record.id
    )
    return {
        "id": record.id,
        "filename": record.filename,
        "content_type": record.content_type,
        "byte_size": record.byte_size,
        "sha256": record.sha256,
        "download_url": f"/v1/artifacts/download?token={token}",
    }


@router.get("/download")
async def download_artifact(
    token: str,
    request: Request,
    service: ArtifactService = Depends(get_artifact_service),
) -> FileResponse:
    record = service.resolve_download_token(token)
    return FileResponse(
        record.storage_path,
        media_type=record.content_type,
        filename=record.filename,
    )
