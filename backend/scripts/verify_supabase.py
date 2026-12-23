"""Verify live Supabase PostgreSQL, migrations, and private storage buckets without printing secrets."""

import sys
from pathlib import Path

import httpx
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.config import get_settings  # noqa: E402
from app.database.session import get_engine  # noqa: E402

EXPECTED_TABLES = [
    "profiles",
    "user_preferences",
    "resumes",
    "resume_analyses",
    "linkedin_profiles",
    "interview_questions",
    "speaking_challenges",
    "gd_topics",
    "aptitude_categories",
    "programming_languages",
    "dsa_topics",
    "coding_problems",
]

EXPECTED_BUCKETS = {
    "resumes",
    "generated-documents",
    "audio-recordings",
    "video-recordings",
}


def main() -> int:
    get_settings.cache_clear()
    settings = get_settings()

    missing = []
    if not settings.supabase_url or "your-project-ref" in settings.supabase_url:
        missing.append("SUPABASE_URL")
    if not settings.supabase_anon_key or "your-supabase-anon-key" in settings.supabase_anon_key:
        missing.append("SUPABASE_ANON_KEY")
    if not settings.supabase_service_role_key or "your-supabase-service-role-key" in settings.supabase_service_role_key:
        missing.append("SUPABASE_SERVICE_ROLE_KEY")
    if not settings.database_url or "your-project-ref" in settings.database_url or settings.database_url.startswith("sqlite"):
        missing.append("DATABASE_URL")

    if missing:
        print(f"[FAIL] Please fill these keys in backend/.env first: {', '.join(missing)}")
        return 1

    print("[OK] backend/.env keys are populated.")

    try:
        engine = get_engine()
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            rows = conn.execute(
                text(
                    "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
                )
            ).fetchall()
            bucket_rows = conn.execute(
                text("SELECT id, public FROM storage.buckets")
            ).fetchall()
        existing_tables = {r[0] for r in rows}
        missing_tables = [t for t in EXPECTED_TABLES if t not in existing_tables]
        if missing_tables:
            print(f"[FAIL] Missing tables in public schema: {', '.join(missing_tables)}")
            print("       Run migrations 0001 through 0005 in Supabase SQL Editor.")
            return 1
        print(f"[OK] Connected to Supabase PostgreSQL ({len(existing_tables)} public tables found).")
        db_buckets = {r[0]: r[1] for r in bucket_rows}
        missing_db_buckets = EXPECTED_BUCKETS - set(db_buckets.keys())
        if missing_db_buckets:
            print(f"[FAIL] Missing storage buckets in DB: {', '.join(sorted(missing_db_buckets))}")
            return 1
        print("[OK] All 4 private storage buckets exist in Supabase database.")
    except Exception as exc:
        print(f"[FAIL] PostgreSQL connection failed: {type(exc).__name__}: {exc}")
        return 1

    try:
        key = settings.supabase_service_role_key.strip()
        storage_headers = {
            "apikey": key,
            "Authorization": f"Bearer {key}",
        }
        res = httpx.get(
            f"{settings.supabase_url.rstrip('/')}/storage/v1/bucket",
            headers=storage_headers,
            timeout=15.0,
        )
        if res.status_code != 200:
            key_kind = "sb_secret_" if key.startswith("sb_secret_") else ("jwt" if key.startswith("eyJ") else "other")
            print(f"[FAIL] Storage API check failed (HTTP {res.status_code}, key_kind={key_kind}): {res.text}")
            return 1
        buckets = {b["name"]: b.get("public", True) for b in res.json()}
        missing_buckets = EXPECTED_BUCKETS - set(buckets.keys())
        if missing_buckets:
            print(f"[FAIL] Missing private storage buckets: {', '.join(sorted(missing_buckets))}")
            return 1
        public_buckets = [b for b in EXPECTED_BUCKETS if buckets.get(b) is True]
        if public_buckets:
            print(f"[WARN] These buckets should be private: {', '.join(public_buckets)}")
        print("[OK] All 4 private Supabase Storage buckets verified.")
    except Exception as exc:
        print(f"[FAIL] Storage check failed: {type(exc).__name__}: {exc}")
        return 1

    print("\nALL CHECKS PASSED: CareerPath is connected to your Supabase project.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
