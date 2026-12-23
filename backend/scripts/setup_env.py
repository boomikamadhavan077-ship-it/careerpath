"""Interactive local setup helper to save your Supabase keys into frontend/.env and backend/.env."""

from getpass import getpass
from pathlib import Path
import sys
from urllib.parse import quote_plus

ROOT = Path(__file__).resolve().parents[2]
BACKEND_ENV = ROOT / "backend" / ".env"
FRONTEND_ENV = ROOT / "frontend" / ".env"

PROJECT_URL = "https://mpwdyxujzzuwtwnwhmhh.supabase.co"
LAN_API_URL = "http://10.170.203.167:8000"


def _clean(value: str) -> str:
    return value.strip().strip('"').strip("'")


def _read_existing(path: Path, key: str) -> str:
    if not path.exists():
        return ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(f"{key}="):
            val = line.split("=", 1)[1].strip()
            if val and "your-supabase" not in val:
                return val
    return ""


def main() -> int:
    print("=== CareerPath Supabase Setup Helper ===\n")
    print(f"Project URL: {PROJECT_URL}")
    print(f"Backend LAN URL for Expo Go: {LAN_API_URL}\n")

    existing_pub = _read_existing(BACKEND_ENV, "SUPABASE_ANON_KEY")
    existing_sec = _read_existing(BACKEND_ENV, "SUPABASE_SERVICE_ROLE_KEY")

    if existing_pub:
        pub_input = _clean(input("1. Publishable key (already saved - press Enter to keep, or paste new): "))
        pub_key = pub_input or existing_pub
    else:
        pub_key = _clean(input("1. Paste your Supabase Publishable key (sb_publishable_...): "))
    if not pub_key:
        print("Publishable key cannot be empty.")
        return 1

    if existing_sec:
        sec_input = _clean(input("2. Secret / service_role key (already saved - press Enter to keep, or paste new): "))
        secret_key = sec_input or existing_sec
    else:
        secret_key = _clean(input("2. Paste your Supabase service_role key (eyJ...): "))
    if not secret_key:
        print("Secret key cannot be empty.")
        return 1

    existing_db = _read_existing(BACKEND_ENV, "DATABASE_URL")
    if existing_db and existing_db.startswith("postgres"):
        db_input = _clean(
            input("3. Session pooler URI (already saved - press Enter to keep/update password, or paste new): ")
        )
        db_uri = db_input or existing_db
    else:
        db_uri = _clean(
            input("3. Paste your Supabase Session pooler URI (starts with postgresql://...): ")
        )
    if not db_uri.startswith("postgres"):
        print("\n[!] That does not look like a PostgreSQL connection string (it must start with postgresql://).")
        print("    In Supabase 'Connect to your project', click 'Direct (Connection string)',")
        print("    select Method: 'Session pooler', and copy the URI.")
        return 1

    for placeholder in ("[YOUR-PASSWORD]", "[YOUR-DATABASE-PASSWORD]"):
        if placeholder in db_uri:
            db_pass = input("   Type or paste your Supabase database password: ").strip()
            db_uri = db_uri.replace(placeholder, quote_plus(db_pass))
            break
    else:
        if ":@" in db_uri or not db_input:
            db_pass = input(
                "   Type or paste your Supabase database password (or press Enter to keep saved): "
            ).strip()
            if db_pass:
                prefix, rest = db_uri.split("://", 1)
                creds, host_part = rest.split("@", 1)
                user_part = creds.split(":", 1)[0]
                db_uri = f"{prefix}://{user_part}:{quote_plus(db_pass)}@{host_part}"

    frontend_content = (
        f"EXPO_PUBLIC_SUPABASE_URL={PROJECT_URL}\n"
        f"EXPO_PUBLIC_SUPABASE_ANON_KEY={pub_key}\n"
        f"EXPO_PUBLIC_API_URL={LAN_API_URL}\n"
    )
    FRONTEND_ENV.write_text(frontend_content, encoding="utf-8")

    backend_content = (
        "APP_NAME=CareerPath API\n"
        "APP_VERSION=0.5.0\n"
        "ENVIRONMENT=development\n"
        "DEBUG=false\n"
        "CORS_ORIGINS=http://localhost:8081,http://localhost:19006\n"
        f"SUPABASE_URL={PROJECT_URL}\n"
        f"SUPABASE_ANON_KEY={pub_key}\n"
        f"SUPABASE_SERVICE_ROLE_KEY={secret_key}\n"
        "SUPABASE_JWT_SECRET=\n"
        f"DATABASE_URL={db_uri}\n"
        "LLM_API_URL=\n"
        "LLM_API_KEY=\n"
        "LLM_MODEL=gpt-4o-mini\n"
        "JUDGE0_API_URL=\n"
        "JUDGE0_API_KEY=\n"
        "WHISPER_MODEL_SIZE=tiny\n"
        "RATE_LIMIT_DEFAULT=60/minute\n"
    )
    BACKEND_ENV.write_text(backend_content, encoding="utf-8")

    print("\n[OK] Saved frontend/.env and backend/.env locally.")
    print("Now verifying Supabase connection...\n")

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import verify_supabase  # noqa: E402

    return verify_supabase.main()


if __name__ == "__main__":
    raise SystemExit(main())
