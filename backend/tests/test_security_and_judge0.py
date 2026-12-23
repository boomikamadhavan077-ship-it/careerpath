import uuid
from unittest.mock import MagicMock, patch

from tests.conftest import make_test_token


def _onboard(client, token: str, email: str):
    client.post(
        "/api/v1/profile/onboarding",
        json={
            "full_name": "Test User",
            "email": email,
            "education_level": "Undergraduate",
            "degree": "B.Tech",
            "department": "AI and Data Science",
            "graduation_year": 2027,
            "target_job_role": "Software Developer",
            "preferred_language": "Python",
            "skill_level": "Intermediate",
            "daily_prep_minutes": 60,
            "target_companies": [],
            "theme_preference": "system",
            "ai_processing_consent": False,
        },
        headers={"Authorization": f"Bearer {token}"},
    )


def test_unauthenticated_access_blocked_across_all_modules(client):
    protected_gets = [
        "/api/v1/resume/files",
        "/api/v1/resume/analyses",
        "/api/v1/linkedin/content",
        "/api/v1/interview/questions",
        "/api/v1/communication/challenge",
        "/api/v1/gd/topics",
        "/api/v1/aptitude/categories",
        "/api/v1/programming/modules",
        "/api/v1/dsa/topics",
        "/api/v1/progress/dashboard",
    ]
    for path in protected_gets:
        assert client.get(path).status_code == 401


def test_upload_rejects_oversized_and_bad_extensions_and_cross_user_comm_access(client):
    user_a = uuid.uuid4()
    user_b = uuid.uuid4()
    token_a = make_test_token(user_a, "sec_a@example.com")
    token_b = make_test_token(user_b, "sec_b@example.com")
    _onboard(client, token_a, "sec_a@example.com")
    _onboard(client, token_b, "sec_b@example.com")

    # Reject .exe resume upload
    bad_ext = client.post(
        "/api/v1/resume/upload",
        files={"file": ("malware.exe", b"%PDF-1.4 fake", "application/octet-stream")},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert bad_ext.status_code == 400

    # Reject oversized resume (>5 MB)
    oversized = client.post(
        "/api/v1/resume/upload",
        files={"file": ("huge.pdf", b"%PDF-" + (b"0" * (5 * 1024 * 1024 + 10)), "application/pdf")},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert oversized.status_code == 413

    # User A creates speaking attempt; User B cannot fetch or delete it
    att = client.post(
        "/api/v1/communication/attempts",
        data={"day_number": "2", "media_type": "audio", "duration_seconds": "30", "transcript_override": "Hello world test."},
        files={"file": ("clip.m4a", b"\x00\x00\x00\x20ftypM4A \x00\x00\x00\x00AUDIOBYTES", "audio/mp4")},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert att.status_code == 200
    att_id = att.json()["id"]

    assert client.get(f"/api/v1/communication/attempts/{att_id}", headers={"Authorization": f"Bearer {token_b}"}).status_code == 404
    assert client.delete(f"/api/v1/communication/attempts/{att_id}", headers={"Authorization": f"Bearer {token_b}"}).status_code == 404


def test_judge0_sandbox_submission_with_mocked_external_runner(client, monkeypatch):
    token = make_test_token(uuid.uuid4(), "coder@example.com")
    _onboard(client, token, "coder@example.com")

    probs = client.get("/api/v1/programming/problems", headers={"Authorization": f"Bearer {token}"}).json()
    prob_id = probs[0]["id"]

    monkeypatch.setenv("JUDGE0_API_URL", "https://judge0-sandbox.example.com")
    from app.core.config import get_settings
    get_settings.cache_clear()

    mock_resp = MagicMock()
    mock_resp.status_code = 201
    mock_resp.json.return_value = {
        "status": {"description": "Accepted"},
        "stdout": "0 1\n",
        "stderr": "",
        "time": "0.021",
    }

    with patch("app.services.programming_service.httpx.Client") as mock_client_cls:
        mock_client_cls.return_value.__enter__.return_value.post.return_value = mock_resp
        sub = client.post(
            "/api/v1/programming/submissions",
            json={
                "problem_id": prob_id,
                "language": "python",
                "source_code": "print('0 1')",
            },
            headers={"Authorization": f"Bearer {token}"},
        )

    get_settings.cache_clear()
    assert sub.status_code == 200
    data = sub.json()
    assert data["execution_status"] == "Accepted"
    assert data["passed_count"] == data["total_count"]
