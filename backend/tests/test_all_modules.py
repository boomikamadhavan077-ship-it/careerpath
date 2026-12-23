import io
import uuid

import docx
import pymupdf

from tests.conftest import make_test_token


def _make_sample_pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    return doc.tobytes()


def _make_sample_docx_bytes(text: str) -> bytes:
    document = docx.Document()
    for line in text.splitlines():
        document.add_paragraph(line)
    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()


def _onboard_user(client, token: str, email: str):
    res = client.post(
        "/api/v1/profile/onboarding",
        json={
            "full_name": "Karan Patel",
            "email": email,
            "education_level": "Undergraduate",
            "degree": "B.Tech",
            "department": "AI and Data Science",
            "college_name": "Tech University",
            "graduation_year": 2027,
            "target_job_role": "Backend Developer",
            "preferred_language": "Python",
            "skill_level": "Intermediate",
            "daily_prep_minutes": 60,
            "target_companies": ["Zoho", "TCS"],
            "theme_preference": "light",
            "ai_processing_consent": False,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200


def test_resume_upload_validation_analysis_draft_and_isolation(client):
    user_a = uuid.uuid4()
    user_b = uuid.uuid4()
    token_a = make_test_token(user_a, "a@example.com")
    token_b = make_test_token(user_b, "b@example.com")
    _onboard_user(client, token_a, "a@example.com")
    _onboard_user(client, token_b, "b@example.com")

    # Reject disguised executable claiming .pdf
    bad_upload = client.post(
        "/api/v1/resume/upload",
        files={"file": ("fake.pdf", b"MZ-NOT-A-PDF", "application/pdf")},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert bad_upload.status_code == 400

    resume_text = (
        "Karan Patel karan@example.com github.com/karan\n"
        "Education: B.Tech AI & Data Science 2027\n"
        "Skills: Python, FastAPI, SQL, PostgreSQL, Git, REST API\n"
        "Projects: Built CareerPath backend API reducing latency by 35% for 200 users."
    )
    pdf_bytes = _make_sample_pdf_bytes(resume_text)
    upload_res = client.post(
        "/api/v1/resume/upload",
        files={"file": ("karan_resume.pdf", pdf_bytes, "application/pdf")},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert upload_res.status_code == 200
    resume_id = upload_res.json()["id"]

    # Also test DOCX extraction
    docx_bytes = _make_sample_docx_bytes(resume_text)
    docx_res = client.post(
        "/api/v1/resume/upload",
        files={
            "file": (
                "karan_resume.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert docx_res.status_code == 200

    # Analyse against JD
    analyse_res = client.post(
        "/api/v1/resume/analyse",
        json={
            "resume_id": resume_id,
            "job_title": "Backend Developer",
            "company": "Zoho",
            "job_description_text": (
                "Looking for Backend Developer skilled in Python, FastAPI, PostgreSQL, Docker, and Unit Testing."
            ),
        },
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert analyse_res.status_code == 200
    body = analyse_res.json()
    assert 0 <= body["estimated_score"] <= 100
    assert "python" in body["matching_skills"]
    assert "docker" in body["missing_skills"]
    assert "NOT an actual company ATS" in body["methodology_note"]

    analysis_id = body["id"]

    # Cross-user isolation: User B cannot view User A's analysis
    forbidden_res = client.get(
        f"/api/v1/resume/analyses/{analysis_id}",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert forbidden_res.status_code == 404

    # Edit draft and download DOCX
    patch_draft = client.patch(
        f"/api/v1/resume/analyses/{analysis_id}/draft",
        json={"improved_draft_text": resume_text + "\nAdded Docker learning project."},
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert patch_draft.status_code == 200

    dl_res = client.get(
        f"/api/v1/resume/analyses/{analysis_id}/download",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert dl_res.status_code == 200
    assert dl_res.content.startswith(b"PK\x03\x04")


def test_linkedin_and_interview_modules(client):
    token = make_test_token(uuid.uuid4(), "li@example.com")
    _onboard_user(client, token, "li@example.com")

    li_profile = client.post(
        "/api/v1/linkedin/profile",
        json={
            "headline": "Aspiring Backend Developer | Python & FastAPI",
            "about_text": (
                "I am a B.Tech AI and Data Science student focused on building modular Python FastAPI backend services, "
                "secure REST APIs, and practising DSA daily."
            ),
            "skills": ["Python", "SQL", "Git", "FastAPI", "PostgreSQL"],
            "projects": ["CareerPath API", "Resume Matcher"],
            "experiences": [],
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert li_profile.status_code == 200
    assert li_profile.json()["completeness_score"] >= 60

    gen_res = client.post(
        "/api/v1/linkedin/generate",
        json={"content_type": "post_project", "context_input": "Built a secure REST API"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert gen_res.status_code == 200
    content_id = gen_res.json()["id"]

    edit_res = client.patch(
        f"/api/v1/linkedin/content/{content_id}",
        json={"edited_text": "Edited LinkedIn post text ready to publish.", "status": "scheduled"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert edit_res.status_code == 200
    assert edit_res.json()["status"] == "scheduled"

    q_res = client.get("/api/v1/interview/questions", headers={"Authorization": f"Bearer {token}"})
    assert q_res.status_code == 200
    assert len(q_res.json()) >= 5

    mock_res = client.post(
        "/api/v1/interview/mock",
        json={"role": "Backend Developer", "category": "Behavioural", "difficulty": "Intermediate"},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert mock_res.status_code == 200
    mock_id = mock_res.json()["id"]

    ans_res = client.post(
        f"/api/v1/interview/mock/{mock_id}/answer",
        json={
            "question_prompt": "Describe a difficult bug you fixed.",
            "user_answer": (
                "During our college project, the upload API failed on large files. My goal was to protect "
                "server memory. I implemented byte-size validation and background jobs. As a result, latency dropped by 40%."
            ),
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert ans_res.status_code == 200
    assert ans_res.json()["star_breakdown"]["result"] is True
    assert ans_res.json()["score"] >= 60


def test_communication_gd_aptitude_programming_dsa_and_progress(client):
    token = make_test_token(uuid.uuid4(), "all@example.com")
    _onboard_user(client, token, "all@example.com")

    # 30-day challenge
    days_res = client.get("/api/v1/communication/challenge", headers={"Authorization": f"Bearer {token}"})
    assert days_res.status_code == 200
    assert len(days_res.json()) == 30

    # Upload 2 attempts with transcript override to test metrics + attempt comparison + deletion
    a1 = client.post(
        "/api/v1/communication/attempts",
        data={
            "day_number": "1",
            "media_type": "audio",
            "duration_seconds": "60",
            "transcript_override": "Um hello I am Karan. Actually I am building Python APIs and like I didn't went wrong.",
        },
        files={"file": ("day1_try1.m4a", b"\x00\x00\x00\x20ftypM4A \x00\x00\x00\x00FAKEAUDIO123", "audio/mp4")},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert a1.status_code == 200
    fb1 = a1.json()["feedback"]
    assert fb1["filler_word_count"] >= 3
    assert len(fb1["grammar_issues"]) >= 1
    assert "does NOT measure pronunciation" in fb1["limitations_disclaimer"]

    a2 = client.post(
        "/api/v1/communication/attempts",
        data={
            "day_number": "1",
            "media_type": "audio",
            "duration_seconds": "60",
            "transcript_override": "Hello, I am Karan. I build modular Python APIs with clean automated tests.",
        },
        files={"file": ("day1_try2.m4a", b"\x00\x00\x00\x20ftypM4A \x00\x00\x00\x00FAKEAUDIO456", "audio/mp4")},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert a2.status_code == 200
    assert a2.json()["comparison_with_previous"]["filler_delta"] < 0

    del_a1 = client.delete(
        f"/api/v1/communication/attempts/{a1.json()['id']}",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert del_a1.status_code == 200

    # GD topics & attempt
    gd_topics = client.get("/api/v1/gd/topics", headers={"Authorization": f"Bearer {token}"})
    assert gd_topics.status_code == 200
    assert len(gd_topics.json()) >= 9
    gd_attempt = client.post(
        "/api/v1/gd/attempts",
        json={
            "topic_id": gd_topics.json()[0]["id"],
            "stance": "For",
            "duration_seconds": 120,
            "self_eval_checklist": {"clear_opening": True, "examples_used": True},
            "notes": "Spoke clearly for 2 minutes.",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert gd_attempt.status_code == 200

    # Aptitude test & formula sheet
    topics_res = client.get("/api/v1/aptitude/topics", headers={"Authorization": f"Bearer {token}"})
    assert topics_res.status_code == 200
    sheet_res = client.get(
        f"/api/v1/aptitude/topics/{topics_res.json()[0]['id']}/formula-sheet",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert sheet_res.status_code == 200
    assert b"IMPORTANT FORMULAS" in sheet_res.content

    qs_res = client.get("/api/v1/aptitude/questions", headers={"Authorization": f"Bearer {token}"})
    assert qs_res.status_code == 200
    q_first = qs_res.json()[0]
    test_submit = client.post(
        "/api/v1/aptitude/tests/submit",
        json={
            "topic_id": q_first["topic_id"],
            "time_taken_seconds": 45,
            "answers": [{"question_id": q_first["id"], "selected_option_index": 1}],
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert test_submit.status_code == 200
    assert test_submit.json()["total_questions"] == 1

    # Programming & DSA
    mods_res = client.get("/api/v1/programming/modules", headers={"Authorization": f"Bearer {token}"})
    assert mods_res.status_code == 200
    assert len(mods_res.json()) >= 6
    comp_res = client.post(
        f"/api/v1/programming/modules/{mods_res.json()[0]['id']}/complete",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert comp_res.status_code == 200

    dsa_res = client.get("/api/v1/dsa/topics", headers={"Authorization": f"Bearer {token}"})
    assert dsa_res.status_code == 200
    assert len(dsa_res.json()) == 13
    dsa_upd = client.patch(
        f"/api/v1/dsa/progress/{dsa_res.json()[0]['id']}",
        json={"status": "completed", "notes": "Understood Kadane's algorithm."},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert dsa_upd.status_code == 200

    # Coding submission fails safely with 503 if Judge0 URL is not configured (never runs code locally)
    probs = client.get("/api/v1/programming/problems", headers={"Authorization": f"Bearer {token}"})
    assert probs.status_code == 200
    sub_res = client.post(
        "/api/v1/programming/submissions",
        json={
            "problem_id": probs.json()[0]["id"],
            "language": "python",
            "source_code": "print('0 1')",
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert sub_res.status_code == 503

    # Real Progress Dashboard reflects real recorded activity
    dash_res = client.get("/api/v1/progress/dashboard", headers={"Authorization": f"Bearer {token}"})
    assert dash_res.status_code == 200
    dash = dash_res.json()
    assert dash["metrics"]["aptitude_tests_taken"] == 1
    assert dash["metrics"]["lessons_completed"] == 1
    assert dash["metrics"]["dsa_topics_completed"] == 1
    assert dash["metrics"]["gd_attempts"] == 1
    assert dash["streak_days"] >= 1
