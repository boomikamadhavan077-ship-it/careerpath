import uuid
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.communication import GDAttempt, GDTopic
from app.schemas.communication import GDAttemptCreateRequest
from app.services.activity_service import record_activity

SEED_GD_TOPICS = [
    ("Technology", "Beginner", "Is Remote Work Sustainable for Fresh Graduates?",
     "Explores onboarding, mentorship, and productivity trade-offs for entry-level engineers.",
     ["Wider access to off-campus roles across cities", "Saves commute time for skill building"],
     ["Slower informal mentorship and team bonding", "Home infrastructure and isolation challenges"],
     ["Hybrid models (2-3 office days) balance focus with mentorship."],
     ["Counter: Async documentation can replace casual desk taps if teams are disciplined."],
     ["Good morning everyone. Today's topic touches every graduating student entering the workforce..."],
     ["To conclude, structured hybrid onboarding offers freshers the best balance of mentorship and flexibility."]),
    ("Artificial Intelligence", "Intermediate", "Will Generative AI Replace Entry-Level Software Engineers?",
     "Examines how AI coding assistants reshape junior responsibilities and skill expectations.",
     ["Automates boilerplate CRUD and simple test scaffolding", "Raises productivity per developer"],
     ["Cannot own ambiguous business requirements or system accountability", "Debugging and security review still require strong fundamentals"],
     ["Students who master fundamentals + AI tooling become significantly more productive."],
     ["Counter: Automation historically shifts entry-level tasks upward rather than eliminating engineering judgment."],
     ["AI has rapidly changed how code is written, which brings us to an important question..."],
     ["In summary, AI will not replace engineers who understand fundamentals; it will replace unverified copy-pasting."]),
    ("Education", "Beginner", "Skill-Based Hiring vs. CGPA Cutoffs in Campus Placements",
     "Evaluates fairness and practicality of academic cutoffs versus portfolio assessments.",
     ["Projects and coding skills reflect job readiness better than rote exams"],
     ["Companies receive thousands of applications and use CGPA as a quick initial filter"],
     ["Combining baseline academic consistency with practical assessments is fairest."],
     ["Counter: Without standardized filters, high-volume campus drives face screening bottlenecks."],
     ["Every placement season, students debate whether marks or skills matter more..."],
     ["Ultimately, strong fundamentals keep your CGPA safe while real projects distinguish you in interviews."]),
    ("Business", "Intermediate", "Startups vs. Established MNCs for a Fresh Graduate's First Job",
     "Compares breadth of ownership at startups with structured training at large enterprises.",
     ["Startups offer faster ownership and end-to-end product exposure"],
     ["MNCs provide structured training, brand stability, and larger mentorship cohorts"],
     ["Choice depends on individual risk appetite and learning style."],
     ["Counter: Not all startups lack structure; some engineering-first startups mentor closely."],
     ["Choosing a first workplace sets the tone for early career habits..."],
     ["Neither path is universally superior; clear ownership and continuous learning matter in both."]),
    ("Environment", "Beginner", "Green Tech & Electric Mobility: Opportunity or Infrastructure Bottleneck?",
     "Discusses sustainability mandates alongside grid readiness and battery recycling.",
     ["Reduces urban emissions and drives clean-energy innovation"],
     ["Charging infrastructure and battery supply chains remain uneven"],
     ["Phased adoption paired with grid investment accelerates transition."],
     ["Counter: Ignoring transition today locks in higher climate costs tomorrow."],
     ["Sustainable engineering is moving from policy papers into everyday consumer products..."],
     ["Balanced policy, charging expansion, and battery recycling will decide green mobility's pace."]),
    ("Society", "Intermediate", "Digital Privacy vs. Personalised Convenience in Everyday Apps",
     "Addresses user consent, data minimization, and security trade-offs.",
     ["Personalisation saves time and tailors learning/health tools"],
     ["Excessive data collection risks breaches and profiling without informed consent"],
     ["Privacy-by-design and explicit opt-in consent build lasting user trust."],
     ["Counter: Many free services rely on data-driven improvements, so transparency is key."],
     ["Every free app asks for permissions, raising a core ethical question..."],
     ["Responsible engineering means collecting only necessary data with clear user control."]),
    ("Current affairs", "Advanced", "Global Tech Layoffs: Reskilling Mandate for Graduates",
     "Analyses market cycles, AI shifts, and why adaptable fundamentals protect careers.",
     ["Encourages realistic salary expectations and deeper foundational skills"],
     ["Creates anxiety and higher competition for entry-level openings"],
     ["T-shaped skills (deep core + adjacent domain awareness) improve resilience."],
     ["Counter: Hiring slows in cycles, not permanently; essential engineering demand continues."],
     ["Recent hiring shifts remind us that adaptability is a core career skill..."],
     ["Focusing on timeless problem-solving and communication keeps graduates resilient across market cycles."]),
    ("Employment", "Intermediate", "Gig Economy & Freelancing: Career Booster or Safety Net Gap?",
     "Examines flexible project work versus long-term benefits and income stability.",
     ["Provides real client exposure and flexible income during college"],
     ["Lacks health/retirement benefits and predictable income"],
     ["Great as a college portfolio builder; evaluate full-time stability carefully."],
     ["Counter: Specialized consultants often out-earn traditional roles once established."],
     ["Flexible digital platforms have opened global freelance work to students..."],
     ["Freelancing is a strong launchpad when paired with clear contracts and continuous upskilling."]),
    ("Economy", "Advanced", "India's Digital Public Infrastructure (UPI/ONDC) as a Growth Engine",
     "Explores open interoperable digital rails and startup innovation.",
     ["Lowers transaction friction and brings small merchants into formal credit"],
     ["Requires continuous cybersecurity hardening and digital literacy"],
     ["Open protocols foster fair competition without platform lock-in."],
     ["Counter: Rapid adoption also demands strong grievance redressal and fraud prevention."],
     ["Interoperable digital infrastructure has transformed everyday commerce in India..."],
     ["Sustaining this momentum requires equal investment in cybersecurity and inclusive access."]),
]


def ensure_gd_topics_seeded(db: Session) -> None:
    if db.query(GDTopic).count() > 0:
        return
    for cat, diff, title, expl, fp, ap, sp, ca, oe, ce in SEED_GD_TOPICS:
        db.add(
            GDTopic(
                category=cat,
                difficulty=diff,
                title=title,
                explanation=expl,
                for_points=fp,
                against_points=ap,
                supporting_points=sp,
                counterarguments=ca,
                opening_examples=oe,
                conclusion_examples=ce,
            )
        )
    db.commit()


def create_gd_attempt(db: Session, user_id: uuid.UUID, payload: GDAttemptCreateRequest) -> GDAttempt:
    ensure_gd_topics_seeded(db)
    topic = db.query(GDTopic).filter(GDTopic.id == payload.topic_id).first()
    if not topic:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="GD topic not found.")
    attempt = GDAttempt(
        user_id=user_id,
        topic_id=payload.topic_id,
        stance=payload.stance,
        duration_seconds=payload.duration_seconds,
        self_eval_checklist=payload.self_eval_checklist,
        notes=payload.notes.strip(),
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    checked = sum(1 for v in payload.self_eval_checklist.values() if v)
    total = max(len(payload.self_eval_checklist), 1)
    score = int(round((checked / total) * 100)) if payload.self_eval_checklist else None

    record_activity(
        db,
        user_id=user_id,
        module="group_discussion",
        action=f"Practised GD ({payload.stance})",
        reference_id=attempt.id,
        score=score,
        duration_seconds=payload.duration_seconds,
    )
    return attempt
