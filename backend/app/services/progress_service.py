from datetime import date, datetime, timedelta, timezone
from typing import Dict, List
import uuid

from sqlalchemy.orm import Session

from app.models.communication import GDAttempt, SpeakingAttempt
from app.models.learning import CodingSubmission, DSAProgress, TestAttempt, UserModuleProgress
from app.models.placement import ActivityHistory, DailyGoal, InterviewAttempt, ResumeAnalysis
from app.models.profile import Profile
from app.services.profile_service import build_recommended_paths


def _compute_streak_days(activity_dates: List[date]) -> int:
    if not activity_dates:
        return 0
    unique_dates = set(activity_dates)
    today = date.today()
    cursor = today if today in unique_dates else (today - timedelta(days=1))
    streak = 0
    while cursor in unique_dates:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def get_dashboard_summary(db: Session, user_id: uuid.UUID) -> dict:
    """Calculate strictly real metrics from database activity — zero fake numbers."""
    today = date.today()
    goals = (
        db.query(DailyGoal)
        .filter(DailyGoal.user_id == user_id, DailyGoal.goal_date == today)
        .all()
    )

    activities = (
        db.query(ActivityHistory)
        .filter(ActivityHistory.user_id == user_id)
        .order_by(ActivityHistory.created_at.desc())
        .all()
    )

    active_dates = [a.created_at.date() for a in activities]
    streak_days = _compute_streak_days(active_dates)

    # Weekly (last 7 days) & Monthly (last 30 days) active minutes
    weekly_map: Dict[str, int] = {}
    for i in range(6, -1, -1):
        d = today - timedelta(days=i)
        weekly_map[d.isoformat()] = 0

    now = datetime.now(timezone.utc)
    thirty_days_ago = now - timedelta(days=30)
    monthly_minutes = 0
    for act in activities:
        act_date = act.created_at.date().isoformat()
        mins = max(1, act.duration_seconds // 60) if act.duration_seconds > 0 else 0
        if act_date in weekly_map:
            weekly_map[act_date] += mins
        created_aware = (
            act.created_at
            if act.created_at.tzinfo is not None
            else act.created_at.replace(tzinfo=timezone.utc)
        )
        if created_aware >= thirty_days_ago:
            monthly_minutes += mins

    resume_count = db.query(ResumeAnalysis).filter(ResumeAnalysis.user_id == user_id).count()
    interview_count = db.query(InterviewAttempt).filter(InterviewAttempt.user_id == user_id).count()
    comm_attempts = db.query(SpeakingAttempt).filter(SpeakingAttempt.user_id == user_id).all()
    gd_count = db.query(GDAttempt).filter(GDAttempt.user_id == user_id).count()
    aptitude_attempts = db.query(TestAttempt).filter(TestAttempt.user_id == user_id).all()
    lessons_completed = db.query(UserModuleProgress).filter(
        UserModuleProgress.user_id == user_id, UserModuleProgress.is_completed.is_(True)
    ).count()
    dsa_completed = db.query(DSAProgress).filter(
        DSAProgress.user_id == user_id, DSAProgress.status == "completed"
    ).count()
    coding_solved = (
        db.query(CodingSubmission.problem_id)
        .filter(CodingSubmission.user_id == user_id, CodingSubmission.execution_status == "Accepted")
        .distinct()
        .count()
    )

    aptitude_avg = 0.0
    if aptitude_attempts:
        pcts = [
            (a.score / a.total_questions) * 100.0
            for a in aptitude_attempts
            if a.total_questions > 0
        ]
        aptitude_avg = round(sum(pcts) / len(pcts), 1) if pcts else 0.0

    profile = db.query(Profile).filter(Profile.id == user_id).first()
    recommendations = (
        [r.model_dump() for r in build_recommended_paths(profile.preferences)]
        if profile
        else []
    )

    return {
        "streak_days": streak_days,
        "total_activities": len(activities),
        "monthly_active_minutes": monthly_minutes,
        "weekly_minutes": [{"date": k, "minutes": v} for k, v in weekly_map.items()],
        "metrics": {
            "resume_analyses": resume_count,
            "interview_attempts": interview_count,
            "communication_days_practised": len({a.day_number for a in comm_attempts}),
            "communication_attempts": len(comm_attempts),
            "gd_attempts": gd_count,
            "aptitude_tests_taken": len(aptitude_attempts),
            "aptitude_avg_percent": aptitude_avg,
            "lessons_completed": lessons_completed,
            "dsa_topics_completed": dsa_completed,
            "coding_problems_solved": coding_solved,
        },
        "today_goals": [
            {
                "id": str(g.id),
                "goal_date": g.goal_date.isoformat(),
                "target_minutes": g.target_minutes,
                "completed_minutes": g.completed_minutes,
                "goal_title": g.goal_title,
                "is_completed": g.is_completed,
            }
            for g in goals
        ],
        "recent_activity": [
            {
                "id": str(a.id),
                "module": a.module,
                "action": a.action,
                "score": a.score,
                "duration_seconds": a.duration_seconds,
                "created_at": a.created_at.isoformat(),
            }
            for a in activities[:15]
        ],
        "recommended_next_steps": recommendations,
    }
