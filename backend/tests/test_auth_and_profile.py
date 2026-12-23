import uuid

from tests.conftest import make_test_token


def _sample_onboarding_payload(email: str = "student@example.com") -> dict:
    return {
        "full_name": "Ananya Sharma",
        "email": email,
        "education_level": "Undergraduate",
        "degree": "B.Tech",
        "department": "AI and Data Science",
        "college_name": "ABC Institute of Technology",
        "graduation_year": 2027,
        "target_job_role": "Data Analyst",
        "preferred_language": "Python",
        "skill_level": "Intermediate",
        "daily_prep_minutes": 90,
        "target_companies": ["Zoho", "TCS"],
        "theme_preference": "light",
        "ai_processing_consent": True,
    }


def test_auth_rejects_missing_and_expired_tokens(client):
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.get("/api/v1/profile").status_code == 401

    expired_token = make_test_token(uuid.uuid4(), "expired@example.com", expired=True)
    res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {expired_token}"},
    )
    assert res.status_code == 401

    bad_res = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer not.a.jwt"},
    )
    assert bad_res.status_code == 401


def test_onboarding_profile_update_and_user_isolation(client):
    user_a = uuid.uuid4()
    user_b = uuid.uuid4()
    token_a = make_test_token(user_a, "usera@example.com")
    token_b = make_test_token(user_b, "userb@example.com")

    me_res = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token_a}"})
    assert me_res.status_code == 200
    assert me_res.json()["user_id"] == str(user_a)

    # Before onboarding, profile returns 404
    assert (
        client.get("/api/v1/profile", headers={"Authorization": f"Bearer {token_a}"}).status_code
        == 404
    )

    # Complete onboarding for User A
    onboard_res = client.post(
        "/api/v1/profile/onboarding",
        json=_sample_onboarding_payload("usera@example.com"),
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert onboard_res.status_code == 200
    data = onboard_res.json()
    assert data["onboarding_completed"] is True
    assert data["full_name"] == "Ananya Sharma"
    assert data["preferences"]["target_job_role"] == "Data Analyst"
    assert len(data["recommended_paths"]) >= 3

    # User B does not see User A's profile
    assert (
        client.get("/api/v1/profile", headers={"Authorization": f"Bearer {token_b}"}).status_code
        == 404
    )

    # Update User A profile & consent
    patch_res = client.patch(
        "/api/v1/profile",
        json={"daily_prep_minutes": 120, "target_job_role": "Backend Developer"},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert patch_res.status_code == 200
    updated = patch_res.json()
    assert updated["preferences"]["daily_prep_minutes"] == 120
    assert updated["preferences"]["target_job_role"] == "Backend Developer"

    consent_res = client.patch(
        "/api/v1/profile/consent",
        json={"ai_processing_consent": False},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert consent_res.status_code == 200
    assert consent_res.json()["ai_processing_consent"] is False


def test_onboarding_validation_rejects_invalid_values(client):
    token = make_test_token(uuid.uuid4(), "val@example.com")
    bad_payload = _sample_onboarding_payload("val@example.com")
    bad_payload["graduation_year"] = 1800
    res = client.post(
        "/api/v1/profile/onboarding",
        json=bad_payload,
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 422
