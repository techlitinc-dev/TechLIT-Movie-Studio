import base64
import hashlib


def test_artifact_upload_and_signed_download(client, auth_headers):
    content = b"phase-00-artifact"
    response = client.post(
        "/v1/artifacts",
        json={
            "filename": "manifest.json",
            "content_type": "application/json",
            "content_base64": base64.b64encode(content).decode("ascii"),
            "sha256": hashlib.sha256(content).hexdigest(),
        },
        headers=auth_headers,
    )
    assert response.status_code == 201
    body = response.json()
    assert body["byte_size"] == len(content)
    download = client.get(body["download_url"])
    assert download.status_code == 200
    assert download.content == content


def test_artifact_checksum_mismatch_is_rejected(client, auth_headers):
    response = client.post(
        "/v1/artifacts",
        json={
            "filename": "manifest.json",
            "content_type": "application/json",
            "content_base64": base64.b64encode(b"content").decode("ascii"),
            "sha256": "0" * 64,
        },
        headers=auth_headers,
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "POLICY_VIOLATION"
