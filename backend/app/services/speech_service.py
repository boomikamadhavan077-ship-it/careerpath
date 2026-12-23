import logging
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.database.session import get_session_factory
from app.models.communication import SpeakingAttempt, SpeakingChallenge, SpeakingFeedback
from app.services.activity_service import record_activity
from app.services.storage_service import StorageService
from app.utils.file_validator import build_user_storage_path, validate_media_upload

logger = logging.getLogger("careerpath.speech")

SPEECH_LIMITATIONS_DISCLAIMER = (
    "Automated Estimate Notice: Transcription, words-per-minute, filler words, pauses, and "
    "grammar checks are automated estimates. Speech-to-text alone does NOT measure pronunciation "
    "accuracy, emotions, confidence, or body language."
)

FILLER_PATTERNS = [
    "you know", "kind of", "sort of", "i mean",
    "um", "uh", "like", "basically", "actually", "literally",
]

GRAMMAR_RULES = [
    (re.compile(r"\b(he|she|it)\s+don't\b", re.I), "Use 'doesn't' with singular third-person subjects (he/she/it)."),
    (re.compile(r"\bdidn't\s+(went|came|saw|did|made|took)\b", re.I), "Use the base verb after 'didn't' (e.g., 'didn't go', 'didn't see')."),
    (re.compile(r"\bmore\s+(better|faster|easier|stronger)\b", re.I), "Avoid double comparatives like 'more better'; use 'better'."),
    (re.compile(r"\bi\s+am\s+having\s+a\s+doubt\b", re.I), "In professional English, prefer 'I have a question' over 'I am having a doubt'."),
    (re.compile(r"\brevert\s+back\b", re.I), "'Revert' already means reply/return; use 'reply' or 'get back to you'."),
    (re.compile(r"\bmyself\s+[A-Z][a-z]+\b"), "Introduce yourself with 'I am <Name>' or 'My name is <Name>' instead of 'Myself <Name>'."),
]

CHALLENGE_THEMES = [
    ("Self-Introduction Pitch", "Introduce yourself in 2 minutes covering education, a core skill, and career direction.", ["proficient", "passionate", "foundation", "contribute"], {"good": ["effective", "solid"], "did": ["implemented", "delivered"]}, "Present simple vs. Present perfect for recent projects"),
    ("Favorite Technical Project", "Explain one academic or personal project: problem solved, tech stack, and outcome.", ["architecture", "scalable", "bottleneck", "outcome"], {"made": ["engineered", "built"], "helped": ["enabled", "accelerated"]}, "Past tense consistency when narrating completed work"),
    ("Overcoming a Challenge", "Describe a difficult academic or coding obstacle and how you resolved it.", ["obstacle", "methodical", "diagnose", "resilient"], {"problem": ["bottleneck", "constraint"], "fixed": ["resolved", "mitigated"]}, "Cause-and-effect connectors (consequently, therefore)"),
    ("Why This Role?", "Explain why you are targeting your chosen job role and how you prepare daily.", ["alignment", "curiosity", "measurable", "consistency"], {"want": ["aspire", "aim"], "learn": ["master", "strengthen"]}, "Modal verbs for professional intent"),
    ("Explaining a Complex Concept Simply", "Explain an algorithm, database concept, or ML idea to a non-technical friend.", ["intuition", "analogy", "trade-off", "clarity"], {"hard": ["complex", "intricate"], "use": ["apply", "leverage"]}, "Signposting phrases (First, For example, In summary)"),
    ("Teamwork & Collaboration", "Talk about a time you collaborated in a team project or resolved a disagreement.", ["consensus", "ownership", "feedback", "coordinate"], {"told": ["communicated", "proposed"], "agreed": ["aligned", "compromised"]}, "Active voice for personal accountability"),
]


def ensure_30_day_challenges_seeded(db: Session) -> None:
    if db.query(SpeakingChallenge).count() >= 30:
        return
    existing_days = {row.day_number for row in db.query(SpeakingChallenge.day_number).all()}
    for day in range(1, 31):
        if day in existing_days:
            continue
        title, prompt, vocab, alt, grammar = CHALLENGE_THEMES[(day - 1) % len(CHALLENGE_THEMES)]
        db.add(
            SpeakingChallenge(
                day_number=day,
                title=f"Day {day}: {title}",
                topic_prompt=f"{prompt} (Aim for 2-3 minutes of clear structured speaking.)",
                target_vocabulary=vocab,
                alternative_words=alt,
                grammar_focus=grammar,
                sample_structure="1. Hook / Direct Opening (15s) -> 2. Context & Core Example (90s) -> 3. Outcome & Takeaway (30s)",
            )
        )
    db.commit()


def analyse_transcript_metrics(transcript: str, duration_seconds: int, pause_count: int = 0) -> dict:
    clean_text = transcript.strip()
    words = re.findall(r"\b[\w']+\b", clean_text)
    word_count = len(words)
    minutes = max(duration_seconds / 60.0, 0.25)
    wpm = round(word_count / minutes, 2) if word_count else 0.0

    lower = clean_text.lower()
    filler_detail: Dict[str, int] = {}
    total_fillers = 0
    for filler in FILLER_PATTERNS:
        matches = len(re.findall(r"(?<![a-z])" + re.escape(filler) + r"(?![a-z])", lower))
        if matches:
            filler_detail[filler] = matches
            total_fillers += matches

    repeated: List[str] = []
    lower_words = [w.lower() for w in words]
    for idx in range(1, len(lower_words)):
        if lower_words[idx] == lower_words[idx - 1] and lower_words[idx] not in repeated:
            repeated.append(lower_words[idx])

    sentences = [s.strip() for s in re.split(r"[.!?]+", clean_text) if s.strip()]
    complete_sentences = [s for s in sentences if len(s.split()) >= 4]
    completeness_score = (
        int(round((len(complete_sentences) / len(sentences)) * 100)) if sentences else 0
    )

    grammar_issues: List[Dict[str, str]] = []
    for pattern, suggestion in GRAMMAR_RULES:
        m = pattern.search(clean_text)
        if m:
            grammar_issues.append({"matched": m.group(0), "suggestion": suggestion})

    improvements: List[str] = []
    if total_fillers > 3:
        improvements.append("Replace filler words ('um', 'like', 'basically') with a brief 1-second silent pause.")
    if wpm and wpm < 105:
        improvements.append("Your pace is slightly slow; practise reading concise bullet points aloud to reach 120-150 WPM.")
    elif wpm > 175:
        improvements.append("Your pace is fast (>175 WPM); slow down at key technical terms and pause between points.")
    if repeated:
        improvements.append(f"Avoid consecutive word repetitions ({', '.join(repeated[:4])}).")
    if not improvements:
        improvements.append("Good pacing and sentence completeness. Focus on strong opening and closing lines.")

    clarity_note = (
        f"Estimated {wpm} WPM across {word_count} words with {total_fillers} filler occurrences."
        if word_count
        else "No clear speech words detected in transcript."
    )

    recommendations = improvements + [issue["suggestion"] for issue in grammar_issues[:3]]
    suggested_task = (
        "Re-record a 60-second summary using at least 2 target vocabulary words and zero filler words."
    )

    return {
        "transcript": clean_text,
        "wpm": wpm,
        "filler_word_count": total_fillers,
        "filler_words_detail": filler_detail,
        "long_pauses_count": pause_count,
        "repeated_words": repeated[:10],
        "sentence_completeness_score": completeness_score,
        "grammar_issues": grammar_issues,
        "sentence_improvements": improvements,
        "clarity_note": clarity_note,
        "recommendations": recommendations,
        "suggested_task": suggested_task,
        "limitations_disclaimer": SPEECH_LIMITATIONS_DISCLAIMER,
    }


def _transcribe_media_bytes(media_bytes: bytes, media_type: str, ext: str, model_size: str) -> Tuple[str, int]:
    """Extract audio with FFmpeg (if video) and transcribe via faster-whisper if installed."""
    with tempfile.TemporaryDirectory() as tmpdir:
        raw_path = Path(tmpdir) / f"input.{ext}"
        raw_path.write_bytes(media_bytes)
        audio_path = raw_path

        if media_type == "video" or ext not in ("wav", "mp3"):
            ffmpeg_bin = shutil.which("ffmpeg")
            if ffmpeg_bin:
                wav_path = Path(tmpdir) / "extracted.wav"
                proc = subprocess.run(  # noqa: S603
                    [ffmpeg_bin, "-y", "-i", str(raw_path), "-vn", "-ac", "1", "-ar", "16000", str(wav_path)],
                    capture_output=True,
                    timeout=60,
                )
                if proc.returncode == 0 and wav_path.exists():
                    audio_path = wav_path
            elif media_type == "video":
                raise RuntimeError(
                    "FFmpeg is not installed on the server PATH. Install FFmpeg to extract audio from video recordings."
                )

        try:
            from faster_whisper import WhisperModel  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "faster-whisper is not installed on the server. Install faster-whisper or pass transcript text."
            ) from exc

        model = WhisperModel(model_size, device="cpu", compute_type="int8")
        segments, _info = model.transcribe(str(audio_path), beam_size=1)
        seg_list = list(segments)
        transcript = " ".join(seg.text.strip() for seg in seg_list if seg.text.strip())
        long_pauses = 0
        for idx in range(1, len(seg_list)):
            gap = seg_list[idx].start - seg_list[idx - 1].end
            if gap >= 1.5:
                long_pauses += 1
        return transcript, long_pauses


def create_speaking_attempt(
    db: Session,
    settings: Settings,
    user_id: uuid.UUID,
    day_number: int,
    media_type: str,
    duration_seconds: int,
    filename: str,
    content: bytes,
    content_type: str,
    transcript_override: Optional[str] = None,
) -> tuple[SpeakingAttempt, str]:
    ensure_30_day_challenges_seeded(db)
    ext = validate_media_upload(filename, content, media_type)

    existing_count = (
        db.query(SpeakingAttempt)
        .filter(SpeakingAttempt.user_id == user_id, SpeakingAttempt.day_number == day_number)
        .count()
    )

    bucket = "audio-recordings" if media_type == "audio" else "video-recordings"
    storage_path = build_user_storage_path(user_id, f"day-{day_number}", filename)
    StorageService(settings).upload_bytes(bucket, storage_path, content, content_type)

    attempt = SpeakingAttempt(
        user_id=user_id,
        day_number=day_number,
        attempt_number=existing_count + 1,
        media_type=media_type,
        storage_path=storage_path,
        duration_seconds=max(1, duration_seconds),
        processing_status="pending",
    )
    db.add(attempt)
    db.commit()
    db.refresh(attempt)

    if transcript_override and transcript_override.strip():
        _save_completed_feedback(db, user_id, attempt, transcript_override.strip(), pause_count=0)

    return attempt, ext


def _save_completed_feedback(
    db: Session,
    user_id: uuid.UUID,
    attempt: SpeakingAttempt,
    transcript: str,
    pause_count: int,
) -> None:
    metrics = analyse_transcript_metrics(transcript, attempt.duration_seconds, pause_count=pause_count)
    feedback = SpeakingFeedback(user_id=user_id, attempt_id=attempt.id, **metrics)
    db.add(feedback)
    attempt.processing_status = "completed"
    db.commit()

    record_activity(
        db,
        user_id=user_id,
        module="communication",
        action=f"Completed Day {attempt.day_number} speaking attempt #{attempt.attempt_number}",
        reference_id=attempt.id,
        score=metrics["sentence_completeness_score"],
        duration_seconds=attempt.duration_seconds,
    )


def process_speaking_attempt_bg(
    attempt_id: uuid.UUID,
    user_id: uuid.UUID,
    media_type: str,
    ext: str,
    storage_path: str,
    settings: Settings,
) -> None:
    SessionLocal = get_session_factory()
    db = SessionLocal()
    try:
        attempt = (
            db.query(SpeakingAttempt)
            .filter(SpeakingAttempt.id == attempt_id, SpeakingAttempt.user_id == user_id)
            .first()
        )
        if not attempt or attempt.processing_status == "completed":
            return

        attempt.processing_status = "processing"
        db.commit()

        bucket = "audio-recordings" if media_type == "audio" else "video-recordings"
        media_bytes = StorageService(settings).download_bytes(bucket, storage_path)
        transcript, long_pauses = _transcribe_media_bytes(
            media_bytes, media_type, ext, settings.whisper_model_size
        )
        _save_completed_feedback(db, user_id, attempt, transcript, pause_count=long_pauses)
    except Exception as exc:
        logger.warning("Speech processing failed for attempt %s: %s", attempt_id, exc)
        attempt = db.query(SpeakingAttempt).filter(SpeakingAttempt.id == attempt_id).first()
        if attempt:
            attempt.processing_status = "failed"
            feedback = SpeakingFeedback(
                user_id=user_id,
                attempt_id=attempt.id,
                transcript="",
                clarity_note=str(exc),
                limitations_disclaimer=SPEECH_LIMITATIONS_DISCLAIMER,
            )
            db.add(feedback)
            db.commit()
    finally:
        db.close()


def delete_speaking_attempt(
    db: Session,
    settings: Settings,
    user_id: uuid.UUID,
    attempt_id: uuid.UUID,
) -> None:
    attempt = (
        db.query(SpeakingAttempt)
        .filter(SpeakingAttempt.id == attempt_id, SpeakingAttempt.user_id == user_id)
        .first()
    )
    if not attempt:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recording attempt not found.")
    bucket = "audio-recordings" if attempt.media_type == "audio" else "video-recordings"
    StorageService(settings).delete_object(bucket, attempt.storage_path)
    db.delete(attempt)
    db.commit()
