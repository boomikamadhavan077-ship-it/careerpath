import re
from typing import Dict, List, Optional
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.placement import InterviewAttempt, InterviewQuestion, MockInterview
from app.schemas.placement import InterviewAnswerSubmitRequest, MockInterviewCreateRequest
from app.services.activity_service import record_activity

SEED_QUESTIONS = [
    ("Self-Introduction", "Software Developer", None, "Beginner",
     "Tell me about yourself.",
     "I am a final-year B.Tech student specializing in AI and Data Science. Over the last year, I built full-stack and Python backend projects, practised DSA consistently, and I am eager to contribute as a Software Developer.",
     "Keep it to 60-90 seconds: present (education/skills), past (key project/impact), and future (why this role)."),
    ("HR", "Software Developer", None, "Beginner",
     "What are your key strengths and one area you are actively improving?",
     "My strength is breaking down unfamiliar problems methodically and documenting edge cases. Earlier I spent too long perfecting UI details before testing APIs; now I build end-to-end vertical slices first.",
     "Pair a genuine strength backed by a habit with a real, non-fatal improvement area and how you fix it."),
    ("Behavioural", "Software Developer", None, "Intermediate",
     "Describe a time you faced a difficult bug or blocker in a project.",
     "Situation: Our API timed out during large file uploads. Task: I needed to stabilize uploads without blocking requests. Action: I added byte-size checks and moved heavy processing to background tasks. Result: Request latency dropped under 200 ms with zero timeouts.",
     "Structure behavioural stories using STAR: Situation, Task, Action, and measurable Result."),
    ("Situational", "Backend Developer", None, "Intermediate",
     "How would you handle a production endpoint suddenly returning 500 errors after a deployment?",
     "First check logs and recent commits to isolate the failing change, roll back or feature-flag if user impact is high, reproduce locally with a regression test, and then deploy the verified fix.",
     "Interviewers look for calm triage, impact mitigation first, and root-cause verification."),
    ("Project-Based", "Full Stack Developer", None, "Intermediate",
     "Walk me through the architecture and trade-offs of your main portfolio project.",
     "I separated the React Native mobile UI from a Python FastAPI service backed by Supabase PostgreSQL with Row Level Security. This kept secrets off the client and allowed independent testing of business logic.",
     "Explain components, data flow, one concrete security or scaling trade-off, and what you would improve next."),
    ("Technical", "Data Analyst", None, "Beginner",
     "Explain the difference between WHERE and HAVING in SQL with an example.",
     "WHERE filters individual rows before grouping (e.g., filtering orders from 2026), whereas HAVING filters aggregated groups after GROUP BY (e.g., keeping customers with SUM(amount) > 1000).",
     "Give a clear rule of execution order (WHERE -> GROUP BY -> HAVING) plus a concrete query example."),
    ("Technical", "Business Intelligence Analyst", None, "Intermediate",
     "How do you choose between mean and median when reporting business KPIs?",
     "Mean works well for symmetric metrics, while median is safer for skewed distributions such as salaries or order delivery times where outliers distort the average.",
     "Mention outlier sensitivity and tie it directly to executive decision accuracy."),
    ("Company-Specific", "Software Developer", "Zoho", "Intermediate",
     "Indicative Pattern: How would you design and implement a simple URL shortener or string compression utility cleanly without extra libraries?",
     "Use modular helper functions, validate empty or malformed inputs upfront, analyze O(n) time and O(n) space, and write boundary test cases.",
     "Note: Company-specific patterns are indicative examples based on public student experiences, not guaranteed current questions."),
]


def ensure_interview_questions_seeded(db: Session) -> None:
    if db.query(InterviewQuestion).count() > 0:
        return
    for cat, role, comp, diff, q_text, model_ans, expl in SEED_QUESTIONS:
        db.add(
            InterviewQuestion(
                category=cat,
                role=role,
                company_tag=comp,
                difficulty=diff,
                question_text=q_text,
                model_answer=model_ans,
                explanation=expl,
                is_indicative=True,
            )
        )
    db.commit()


def evaluate_star_answer(answer_text: str) -> tuple[Dict[str, bool], Dict[str, object], int]:
    lower = answer_text.lower()
    words = answer_text.split()

    star = {
        "situation": bool(re.search(r"\b(when|during|in my|project|team|situation|context|while)\b", lower)),
        "task": bool(re.search(r"\b(needed to|goal|responsible|task|objective|challenge|aim)\b", lower)),
        "action": bool(re.search(r"\b(i built|i implemented|i designed|i debugged|i used|i created|action|refactored|tested)\b", lower)),
        "result": bool(re.search(r"\b(result|improved|reduced|increased|completed|learned|%|faster|passed)\b", lower)),
    }

    star_hits = sum(1 for v in star.values() if v)
    length_score = 30 if 50 <= len(words) <= 260 else (20 if len(words) >= 25 else 10)
    score = min(100, (star_hits * 17) + length_score + (2 if re.search(r"\d+", answer_text) else 0))

    suggestions: List[str] = []
    if not star["situation"]:
        suggestions.append("Set clear context first (what project/scenario you were in).")
    if not star["task"]:
        suggestions.append("State the specific goal or problem you were responsible for solving.")
    if not star["action"]:
        suggestions.append("Emphasize 'I' actions — exact tools, code, or steps you personally executed.")
    if not star["result"]:
        suggestions.append("End with a concrete outcome or metric showing what changed.")
    if len(words) < 45:
        suggestions.append("Expand your answer slightly (aim for 70-180 words for clear interview delivery).")

    feedback = {
        "word_count": len(words),
        "star_components_detected": star_hits,
        "suggestions": suggestions or ["Well-structured STAR response with clear personal ownership."],
    }
    return star, feedback, score


def create_mock_interview(
    db: Session,
    user_id: uuid.UUID,
    payload: MockInterviewCreateRequest,
) -> MockInterview:
    ensure_interview_questions_seeded(db)
    session_obj = MockInterview(
        user_id=user_id,
        role=payload.role.strip(),
        category=payload.category.strip(),
        difficulty=payload.difficulty,
        status="in_progress",
    )
    db.add(session_obj)
    db.commit()
    db.refresh(session_obj)
    return session_obj


def submit_interview_answer(
    db: Session,
    user_id: uuid.UUID,
    payload: InterviewAnswerSubmitRequest,
    mock_interview_id: Optional[uuid.UUID] = None,
) -> InterviewAttempt:
    mock_obj = None
    if mock_interview_id:
        mock_obj = (
            db.query(MockInterview)
            .filter(MockInterview.id == mock_interview_id, MockInterview.user_id == user_id)
            .first()
        )
        if not mock_obj:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Mock interview session not found.")

    star, feedback, score = evaluate_star_answer(payload.user_answer)

    attempt = InterviewAttempt(
        user_id=user_id,
        mock_interview_id=mock_interview_id,
        question_id=payload.question_id,
        custom_project_title=payload.custom_project_title.strip() if payload.custom_project_title else None,
        question_prompt=payload.question_prompt.strip(),
        user_answer=payload.user_answer.strip(),
        star_breakdown=star,
        feedback=feedback,
        score=score,
    )
    db.add(attempt)
    db.flush()

    if mock_obj:
        attempts = (
            db.query(InterviewAttempt)
            .filter(InterviewAttempt.mock_interview_id == mock_obj.id)
            .all()
        )
        if attempts:
            mock_obj.overall_score = int(round(sum(a.score for a in attempts) / len(attempts)))
            mock_obj.status = "completed"

    db.commit()
    db.refresh(attempt)

    record_activity(
        db,
        user_id=user_id,
        module="interview",
        action=f"Practised interview response ({payload.custom_project_title or 'Q&A'})",
        reference_id=attempt.id,
        score=score,
        duration_seconds=240,
    )
    return attempt
