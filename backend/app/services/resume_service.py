import io
import re
from typing import Dict, List, Tuple
import uuid

import docx
import pymupdf
from fastapi import HTTPException, status
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.placement import JobDescription, Resume, ResumeAnalysis
from app.models.profile import Profile
from app.services.activity_service import record_activity
from app.services.llm_provider import generate_optional_llm_suggestion, sanitize_untrusted_text
from app.services.storage_service import StorageService
from app.utils.file_validator import build_user_storage_path, validate_resume_upload

SKILL_CATALOG = [
    "python", "java", "c++", "c", "javascript", "typescript", "sql", "postgresql",
    "mysql", "react", "react native", "node.js", "fastapi", "django", "flask",
    "spring boot", "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch",
    "power bi", "tableau", "excel", "git", "github", "docker", "kubernetes",
    "aws", "azure", "linux", "rest api", "graphql", "html", "css",
    "data structures", "algorithms", "machine learning", "deep learning",
    "nlp", "data visualization", "statistics", "unit testing", "pytest", "agile",
]

ACTION_VERBS = {
    "built", "developed", "designed", "implemented", "engineered", "optimized",
    "automated", "analyzed", "analysed", "created", "improved", "reduced",
    "increased", "deployed", "integrated", "led", "tested",
}

METHODOLOGY_NOTE = (
    "Estimated Compatibility Notice: This score is an automated estimate computed from "
    "TF-IDF text similarity (45%) and technical skill/keyword coverage (55%) between your "
    "extracted resume text and the pasted job description. It is NOT an actual company ATS "
    "result and never guarantees interview shortlisting or job selection."
)


def extract_resume_text(content: bytes, file_type: str) -> str:
    try:
        if file_type == "pdf":
            with pymupdf.open(stream=content, filetype="pdf") as doc:
                pages = [page.get_text("text") for page in doc]
            text = "\n".join(pages).strip()
        elif file_type == "docx":
            document = docx.Document(io.BytesIO(content))
            paragraphs = [p.text for p in document.paragraphs if p.text.strip()]
            for table in document.tables:
                for row in table.rows:
                    row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_text:
                        paragraphs.append(row_text)
            text = "\n".join(paragraphs).strip()
        else:
            raise HTTPException(status_code=400, detail="Unsupported resume file type.")
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Could not parse text from the uploaded document. Ensure it is not password-protected or corrupted.",
        ) from exc

    if len(text) < 40:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Very little selectable text was found. Scanned image-only PDFs are not supported without OCR.",
        )
    return text


def _find_skills(text_lower: str) -> List[str]:
    found = []
    for skill in SKILL_CATALOG:
        pattern = r"(?<![a-z0-9])" + re.escape(skill) + r"(?![a-z0-9])"
        if re.search(pattern, text_lower):
            found.append(skill)
    return found


def _extract_jd_keywords(jd_text: str, resume_lower: str, limit: int = 12) -> List[str]:
    tokens = re.findall(r"[A-Za-z][A-Za-z0-9+#.-]{2,}", jd_text.lower())
    stopwords = {
        "and", "the", "for", "with", "that", "this", "from", "will", "are", "you",
        "our", "your", "have", "has", "role", "team", "work", "skills", "experience",
        "required", "preferred", "knowledge", "ability", "using", "strong", "good",
    }
    freq: Dict[str, int] = {}
    for tok in tokens:
        if tok not in stopwords and len(tok) <= 25:
            freq[tok] = freq.get(tok, 0) + 1
    ranked = sorted(freq.items(), key=lambda kv: (-kv[1], kv[0]))
    missing = [word for word, _ in ranked if word not in resume_lower]
    return missing[:limit]


def _audit_formatting_and_sections(resume_text: str, jd_lower: str) -> Tuple[List[str], Dict[str, str]]:
    lower = resume_text.lower()
    words = resume_text.split()
    issues: List[str] = []

    if len(words) < 150:
        issues.append("Resume appears very brief (<150 words); expand project outcomes and skills.")
    elif len(words) > 950:
        issues.append("Resume exceeds ~950 words; fresher resumes are usually clearest on 1 page.")

    if "@" not in resume_text:
        issues.append("No email address detected in extracted text.")
    if not re.search(r"(github\.com|linkedin\.com)", lower):
        issues.append("Consider adding your GitHub or LinkedIn profile URL.")
    if not re.search(r"\b(education|b\.tech|b\.e|degree|university|college)\b", lower):
        issues.append("Clear 'Education' section heading not detected.")
    if not re.search(r"\b(project|projects)\b", lower):
        issues.append("Clear 'Projects' section heading not detected.")
    if not re.search(r"\b(skill|skills|technologies)\b", lower):
        issues.append("Clear 'Skills' section heading not detected.")

    # Project impact check
    has_metrics = bool(re.search(r"\b\d+%|\b\d+\+|\b\d+\s*(users|ms|seconds|rows|records)\b", lower))
    has_action_verb = any(v in lower for v in ACTION_VERBS)
    if has_action_verb and has_metrics:
        project_eval = "Projects include action verbs and measurable results."
    elif has_action_verb:
        project_eval = "Projects use action verbs, but adding measurable metrics (e.g., latency, accuracy, users) would strengthen impact."
    else:
        project_eval = "Start project bullets with strong action verbs (Built, Designed, Optimized) and quantify results."

    # Education / certification relevance
    edu_match = bool(re.search(r"\b(b\.tech|b\.e|m\.tech|bca|mca|b\.sc|computer|data science|ai|engineering)\b", lower))
    cert_match = bool(re.search(r"\b(certification|certified|coursera|nptel|aws|google|microsoft)\b", lower))
    edu_eval = (
        "Relevant technical degree detected." if edu_match else "Ensure your degree, branch, and graduation year are clearly listed."
    )
    if cert_match:
        edu_eval += " Certifications section detected."
    elif "certif" in jd_lower:
        edu_eval += " The job description mentions certifications; include any completed relevant certifications."

    exp_match = bool(re.search(r"\b(intern|internship|experience|developer|analyst|freelance)\b", lower))
    exp_eval = (
        "Internship or practical experience references detected."
        if exp_match
        else "No internship/work section detected — emphasize academic/capstone projects and open-source work."
    )

    section_feedback = {
        "project_relevance": project_eval,
        "education_and_certifications": edu_eval,
        "relevant_experience": exp_eval,
    }
    return issues, section_feedback


def _build_editable_draft(
    original_text: str,
    job_title: str,
    matching_skills: List[str],
    missing_skills: List[str],
) -> str:
    notes = [
        f"=== EDITABLE RESUME IMPROVEMENT DRAFT (Target: {job_title}) ===",
        "Note: Only keep skills and experiences you genuinely possess. Never add unverified claims.",
        "",
        "--- Suggested Summary Addition (Edit to match your real background) ---",
        f"Aspiring {job_title} with hands-on project experience in {', '.join(matching_skills[:6]) if matching_skills else 'software development and problem solving'}.",
        "",
    ]
    if missing_skills:
        notes.append(
            f"--- JD Skills to Highlight (Only if you already know them): {', '.join(missing_skills[:8])} ---"
        )
        notes.append("")
    notes.append("--- Preserved Original Resume Content (Refine bullet points below) ---")
    notes.append(original_text)
    return "\n".join(notes)


def upload_resume(
    db: Session,
    settings: Settings,
    user_id: uuid.UUID,
    filename: str,
    content: bytes,
    content_type: str,
) -> Resume:
    file_type = validate_resume_upload(filename, content)
    extracted_text = extract_resume_text(content, file_type)
    storage_path = build_user_storage_path(user_id, "resumes", filename)

    StorageService(settings).upload_bytes("resumes", storage_path, content, content_type)

    resume = Resume(
        user_id=user_id,
        file_name=filename,
        storage_path=storage_path,
        file_type=file_type,
        file_size_bytes=len(content),
        extracted_text=extracted_text,
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)

    record_activity(
        db,
        user_id=user_id,
        module="resume",
        action=f"Uploaded resume: {filename}",
        reference_id=resume.id,
        duration_seconds=120,
    )
    return resume


def analyse_resume(
    db: Session,
    settings: Settings,
    user_id: uuid.UUID,
    resume_id: uuid.UUID,
    job_title: str,
    company: str | None,
    jd_text: str,
) -> ResumeAnalysis:
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == user_id).first()
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    profile = db.query(Profile).filter(Profile.id == user_id).first()
    has_consent = bool(profile and profile.ai_processing_consent)

    jd = JobDescription(
        user_id=user_id,
        title=job_title.strip(),
        company=company.strip() if company else None,
        raw_text=jd_text.strip(),
    )
    db.add(jd)
    db.flush()

    resume_lower = resume.extracted_text.lower()
    jd_lower = jd_text.lower()

    resume_skills = _find_skills(resume_lower)
    jd_skills = _find_skills(jd_lower)
    matching_skills = [s for s in jd_skills if s in resume_skills]
    missing_skills = [s for s in jd_skills if s not in resume_skills]
    missing_keywords = _extract_jd_keywords(jd_text, resume_lower)

    # TF-IDF Cosine Similarity
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
    tfidf_matrix = vectorizer.fit_transform([resume.extracted_text, jd_text])
    sim_score = float(cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0])

    if jd_skills:
        skill_ratio = len(matching_skills) / len(jd_skills)
    else:
        skill_ratio = sim_score

    estimated_score = int(round(min(100.0, max(0.0, (sim_score * 45.0) + (skill_ratio * 55.0)))))
    formatting_issues, section_feedback = _audit_formatting_and_sections(resume.extracted_text, jd_lower)

    recommendations: List[str] = []
    if missing_skills:
        recommendations.append(
            f"If you have experience with {', '.join(missing_skills[:5])}, add concrete project bullets demonstrating them."
        )
    if missing_keywords:
        recommendations.append(
            f"Consider aligning terminology with job description terms where truthful: {', '.join(missing_keywords[:6])}."
        )
    recommendations.extend(formatting_issues[:3])
    if not recommendations:
        recommendations.append("Strong keyword alignment. Refine bullet points with quantifiable outcomes.")

    safe_role = sanitize_untrusted_text(job_title, max_chars=120)
    safe_matching = sanitize_untrusted_text(", ".join(matching_skills), max_chars=300)
    safe_missing = sanitize_untrusted_text(", ".join(missing_skills), max_chars=300)
    llm_note = generate_optional_llm_suggestion(
        settings=settings,
        has_consent=has_consent,
        system_prompt="You are a truthful placement resume coach. Never invent experience or qualifications.",
        user_prompt=(
            f"Target role: <untrusted_input>{safe_role}</untrusted_input>\n"
            f"Matching skills: <untrusted_input>{safe_matching}</untrusted_input>\n"
            f"Missing skills: <untrusted_input>{safe_missing}</untrusted_input>\n"
            "Give 3 concise, honest bullet-improvement tips."
        ),
    )
    if llm_note:
        recommendations.append(f"AI Coach Suggestion: {llm_note}")

    improved_draft = _build_editable_draft(
        resume.extracted_text, job_title, matching_skills, missing_skills
    )

    analysis = ResumeAnalysis(
        user_id=user_id,
        resume_id=resume.id,
        jd_id=jd.id,
        estimated_score=estimated_score,
        matching_skills=matching_skills,
        missing_skills=missing_skills,
        missing_keywords=missing_keywords,
        section_feedback=section_feedback,
        formatting_issues=formatting_issues,
        recommendations=recommendations,
        improved_draft_text=improved_draft,
        methodology_note=METHODOLOGY_NOTE,
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    record_activity(
        db,
        user_id=user_id,
        module="resume",
        action=f"Analysed resume for {job_title}",
        reference_id=analysis.id,
        score=estimated_score,
        duration_seconds=300,
    )
    return analysis


def build_docx_from_draft(draft_text: str) -> bytes:
    document = docx.Document()
    for line in draft_text.splitlines():
        document.add_paragraph(line)
    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()
