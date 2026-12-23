from typing import List
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.learning import AptitudeCategory, AptitudeQuestion, AptitudeTopic, TestAnswer, TestAttempt
from app.schemas.learning import AptitudeTestSubmitRequest, AptitudeTestSubmitResponse, AptitudeResultItem
from app.services.activity_service import record_activity


def ensure_aptitude_seeded(db: Session) -> None:
    if db.query(AptitudeCategory).count() > 0:
        return

    categories = [
        ("quantitative", "Quantitative Aptitude", "Percentages, Profit & Loss, Speed & Distance, Ratio, Probability, Mixtures & Number Systems."),
        ("logical", "Logical Reasoning", "Number Series, Coding-Decoding, Blood Relations, Directions, Seating, Syllogisms & Puzzles."),
        ("verbal", "Verbal Ability", "Grammar, Vocabulary, Synonyms/Antonyms, Sentence Correction, Para Jumbles & Reading Comprehension."),
        ("data-interpretation", "Data Interpretation", "Tables, Bar Charts, Pie Charts, Line Graphs & Case-Based Data Questions."),
    ]
    cat_map = {}
    for slug, name, desc in categories:
        c = AptitudeCategory(slug=slug, name=name, description=desc)
        db.add(c)
        db.flush()
        cat_map[slug] = c.id

    topics = [
        (
            "quantitative", "percentages-profit-loss", "Percentages, Profit & Loss",
            "Percentages express parts per hundred. Profit/Loss is always calculated on Cost Price (CP) unless stated otherwise.",
            ["Percentage = (Part / Whole) * 100", "Profit % = ((SP - CP) / CP) * 100", "Successive % change = a + b + (ab / 100)"],
            [{"question": "A laptop bought at Rs. 40,000 is sold for Rs. 46,000. Find profit %.", "solution": "Profit = 6000. Profit % = (6000 / 40000) * 100 = 15%."}],
            "Key shortcuts: 1/2=50%, 1/3=33.33%, 1/4=25%, 1/5=20%, 1/8=12.5%. Always verify base value!",
            [{"title": "Khan Academy Percentages", "url": "https://www.khanacademy.org/math/cc-sixth-grade-math/cc-6th-ratios-prop-topic"}],
            [
                ("TCS", "Beginner", "If a product's price increases by 20% and then decreases by 20%, what is the net change?", ["No change", "4% decrease", "4% increase", "2% decrease"], 1, "Net change = 20 - 20 + (20 * -20)/100 = -4% (4% decrease)."),
                ("Zoho", "Intermediate", "A shopkeeper marks goods 25% above CP and offers a 10% discount. Find profit %.", ["12.5%", "15%", "10%", "17.5%"], 0, "Let CP = 100 -> MP = 125 -> SP = 125 * 0.9 = 112.5. Profit = 12.5%."),
            ],
        ),
        (
            "quantitative", "time-work-speed", "Time, Work, Speed & Distance",
            "Work rate is inversely proportional to time taken. Convert km/h to m/s by multiplying by 5/18.",
            ["Speed = Distance / Time", "1 km/h = 5/18 m/s", "Combined rate = 1/A + 1/B", "Average speed (equal distance) = 2xy / (x + y)"],
            [{"question": "A completes work in 10 days, B in 15 days. Together?", "solution": "1/10 + 1/15 = 5/30 = 1/6 -> 6 days."}],
            "Use LCM of days as total work units to avoid fractions!",
            [{"title": "NPTEL / Quantitative Foundations", "url": "https://nptel.ac.in"}],
            [
                ("Infosys", "Beginner", "A train 150m long crosses a pole in 10 seconds. Find its speed in km/h.", ["45 km/h", "54 km/h", "60 km/h", "50 km/h"], 1, "Speed = 150/10 = 15 m/s = 15 * (18/5) = 54 km/h."),
                ("Cognizant", "Intermediate", "Pipe A fills a tank in 12 hrs, Pipe B empties it in 18 hrs. If both open, when is it full?", ["30 hrs", "36 hrs", "24 hrs", "18 hrs"], 1, "Net rate = 1/12 - 1/18 = 1/36 -> 36 hours."),
            ],
        ),
        (
            "logical", "series-coding-syllogisms", "Number Series, Coding & Syllogisms",
            "Identify differences, squares/cubes, alternating patterns in series, and use Venn diagrams for syllogisms.",
            ["Check 1st & 2nd order differences", "All A are B + Some B are C -> No definite A-C link", "A=1..Z=26 letter positions"],
            [{"question": "Series: 2, 6, 12, 20, 30, ?", "solution": "Differences are +4, +6, +8, +10, so next is +12 -> 42."}],
            "Memorize EJOTY (5,10,15,20,25) for fast coding-decoding.",
            [{"title": "GeeksforGeeks Logical Puzzles", "url": "https://www.geeksforgeeks.org/puzzles/"}],
            [
                ("Accenture", "Beginner", "Find the missing number: 3, 9, 27, 81, ?", ["162", "243", "210", "324"], 1, "Each term is multiplied by 3: 81 * 3 = 243."),
                ("Hexaware", "Intermediate", "If CAT is coded as 24 (3+1+20), what is DOG?", ["26", "28", "24", "30"], 0, "D=4, O=15, G=7 -> 4 + 15 + 7 = 26."),
            ],
        ),
        (
            "verbal", "grammar-vocabulary-rc", "Grammar, Sentence Correction & Vocabulary",
            "Focus on subject-verb agreement, modifier placement, tense consistency, and contextual vocabulary.",
            ["Neither/Either takes singular verb", "Fewer = countable, Less = uncountable", "Eliminate redundant phrases"],
            [{"question": "Spot error: 'Each of the students have submitted the form.'", "solution": "'Each' is singular -> use 'has submitted'."}],
            "Read the full sentence for subject-verb agreement before picking options.",
            [{"title": "Purdue OWL Grammar Guide", "url": "https://owl.purdue.edu/owl/general_writing/grammar/"}],
            [
                ("Infosys", "Beginner", "Choose the correct sentence:", ["Neither of the answers are correct.", "Neither of the answers is correct.", "Neither answers is correct.", "Neither of the answer are correct."], 1, "'Neither of' takes a singular verb ('is')."),
                ("Accenture", "Intermediate", "Choose the closest synonym for 'MITIGATE':", ["Worsen", "Alleviate", "Ignore", "Multiply"], 1, "'Mitigate' means to make less severe -> Alleviate."),
            ],
        ),
        (
            "data-interpretation", "tables-charts-caselets", "Tables, Bar, Pie & Line Charts",
            "Read units and legends first; approximate ratios cleanly before exact division.",
            ["% Growth = ((New - Old) / Old) * 100", "Pie degree to %: (deg / 360) * 100", "CAGR concept for multi-year growth"],
            [{"question": "Sales rose from 200 to 250 units. Growth %?", "solution": "(50 / 200) * 100 = 25%."}],
            "Always verify whether the question asks percentage points or relative % change.",
            [{"title": "Khan Academy Data & Statistics", "url": "https://www.khanacademy.org/math/statistics-probability"}],
            [
                ("TCS", "Intermediate", "A pie chart shows R&D spends 72 degrees of a Rs. 500 Cr budget. What is R&D spend?", ["Rs. 80 Cr", "Rs. 100 Cr", "Rs. 120 Cr", "Rs. 90 Cr"], 1, "(72 / 360) * 500 = 0.2 * 500 = Rs. 100 Cr."),
            ],
        ),
    ]

    for cat_slug, slug, title, expl, formulas, examples, cheat, links, questions in topics:
        t = AptitudeTopic(
            category_id=cat_map[cat_slug],
            slug=slug,
            title=title,
            concept_explanation=expl,
            important_formulas=formulas,
            solved_examples=examples,
            cheat_sheet_summary=cheat,
            tutorial_links=links,
        )
        db.add(t)
        db.flush()
        for comp, diff, q_text, opts, corr, sol in questions:
            db.add(
                AptitudeQuestion(
                    topic_id=t.id,
                    company_tag=comp,
                    difficulty=diff,
                    question_text=q_text,
                    options=opts,
                    correct_option_index=corr,
                    step_by_step_solution=sol,
                    is_indicative=True,
                )
            )
    db.commit()


def submit_aptitude_test(
    db: Session,
    user_id: uuid.UUID,
    payload: AptitudeTestSubmitRequest,
) -> AptitudeTestSubmitResponse:
    ensure_aptitude_seeded(db)
    q_ids = [ans.question_id for ans in payload.answers]
    questions = db.query(AptitudeQuestion).filter(AptitudeQuestion.id.in_(q_ids)).all()
    q_map = {q.id: q for q in questions}

    if len(q_map) != len(set(q_ids)):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="One or more questions were not found.")

    score = 0
    result_items: List[AptitudeResultItem] = []

    attempt = TestAttempt(
        user_id=user_id,
        topic_id=payload.topic_id,
        company_tag=payload.company_tag,
        score=0,
        total_questions=len(payload.answers),
        time_taken_seconds=payload.time_taken_seconds,
    )
    db.add(attempt)
    db.flush()

    for ans in payload.answers:
        q = q_map[ans.question_id]
        is_correct = ans.selected_option_index == q.correct_option_index
        if is_correct:
            score += 1
        db.add(
            TestAnswer(
                user_id=user_id,
                attempt_id=attempt.id,
                question_id=q.id,
                selected_option_index=ans.selected_option_index,
                is_correct=is_correct,
            )
        )
        result_items.append(
            AptitudeResultItem(
                question_id=q.id,
                selected_option_index=ans.selected_option_index,
                correct_option_index=q.correct_option_index,
                is_correct=is_correct,
                step_by_step_solution=q.step_by_step_solution,
            )
        )

    attempt.score = score
    db.commit()

    percentage = round((score / len(payload.answers)) * 100.0, 2)
    record_activity(
        db,
        user_id=user_id,
        module="aptitude",
        action=f"Completed aptitude test ({score}/{len(payload.answers)})",
        reference_id=attempt.id,
        score=int(round(percentage)),
        duration_seconds=payload.time_taken_seconds,
    )

    return AptitudeTestSubmitResponse(
        attempt_id=attempt.id,
        score=score,
        total_questions=len(payload.answers),
        percentage=percentage,
        results=result_items,
    )
