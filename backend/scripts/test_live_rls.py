"""Live dual-user Supabase Auth, RLS, and Private Storage verification script.

Requires SUPABASE_URL, SUPABASE_ANON_KEY, and SUPABASE_SERVICE_ROLE_KEY in backend/.env.
Creates two ephemeral test accounts (User A & User B), verifies REST RLS + Storage isolation,
and deletes both accounts cleanly when finished.
"""

from pathlib import Path
import sys
import uuid

import httpx

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core.config import get_settings  # noqa: E402


def main() -> int:
    get_settings.cache_clear()
    settings = get_settings()

    if (
        not settings.supabase_url
        or not settings.supabase_anon_key
        or not settings.supabase_service_role_key
        or "your-project-ref" in settings.supabase_url
    ):
        print("[SKIP] Live Supabase credentials not configured.")
        return 1

    base = settings.supabase_url.rstrip("/")
    anon = settings.supabase_anon_key.strip()
    svc = settings.supabase_service_role_key.strip()
    svc_headers = {"apikey": svc, "Authorization": f"Bearer {svc}", "Content-Type": "application/json"}

    tag = uuid.uuid4().hex[:8]
    email_a = f"qa_user_a_{tag}@example.com"
    email_b = f"qa_user_b_{tag}@example.com"
    password = f"TestPass!{tag}99"
    uid_a = uid_b = None

    with httpx.Client(timeout=20.0) as client:
        try:
            # 1. Create two confirmed Auth users via Admin API
            for email in (email_a, email_b):
                res = client.post(
                    f"{base}/auth/v1/admin/users",
                    headers=svc_headers,
                    json={"email": email, "password": password, "email_confirm": True},
                )
                assert res.status_code in (200, 201), f"Create user failed: {res.text}"
                uid = res.json()["id"]
                if email == email_a:
                    uid_a = uid
                else:
                    uid_b = uid

            # 2. Sign in both users with anon key to get real Supabase user JWTs
            def sign_in(email: str) -> str:
                r = client.post(
                    f"{base}/auth/v1/token?grant_type=password",
                    headers={"apikey": anon, "Content-Type": "application/json"},
                    json={"email": email, "password": password},
                )
                assert r.status_code == 200, f"Login failed: {r.text}"
                return r.json()["access_token"]

            tok_a = sign_in(email_a)
            tok_b = sign_in(email_b)

            # 3. Verify anonymous PostgREST access returns 0 profiles / blocked
            anon_res = client.get(
                f"{base}/rest/v1/profiles?select=id,email",
                headers={"apikey": anon},
            )
            assert anon_res.status_code in (200, 401, 403)
            if anon_res.status_code == 200:
                assert anon_res.json() == [], f"Anon user saw profiles: {anon_res.json()}"

            # 4. Update User A profile row via User A JWT (trigger auto-creates row on signup),
            #    and verify User B cannot read or update User A's row
            ins_a = client.patch(
                f"{base}/rest/v1/profiles?id=eq.{uid_a}",
                headers={
                    "apikey": anon,
                    "Authorization": f"Bearer {tok_a}",
                    "Content-Type": "application/json",
                    "Prefer": "return=representation",
                },
                json={"full_name": "QA User A"},
            )
            assert ins_a.status_code in (200, 201), f"User A profile update failed: {ins_a.text}"
            assert len(ins_a.json()) == 1, f"Expected User A profile row from trigger: {ins_a.text}"

            read_b = client.get(
                f"{base}/rest/v1/profiles?id=eq.{uid_a}",
                headers={"apikey": anon, "Authorization": f"Bearer {tok_b}"},
            )
            assert read_b.status_code == 200 and read_b.json() == [], "RLS leak: User B read User A!"

            upd_b = client.patch(
                f"{base}/rest/v1/profiles?id=eq.{uid_a}",
                headers={
                    "apikey": anon,
                    "Authorization": f"Bearer {tok_b}",
                    "Content-Type": "application/json",
                    "Prefer": "return=representation",
                },
                json={"full_name": "Hacked By B"},
            )
            assert upd_b.status_code in (200, 204, 403)
            if upd_b.status_code == 200:
                assert upd_b.json() == [], "RLS leak: User B updated User A!"

            # 5. Storage isolation: User A uploads private object, User B cannot download it
            obj_path = f"{uid_a}/rls_probe.pdf"
            up_a = client.post(
                f"{base}/storage/v1/object/resumes/{obj_path}",
                headers={
                    "apikey": anon,
                    "Authorization": f"Bearer {tok_a}",
                    "Content-Type": "application/pdf",
                },
                content=b"%PDF-1.4 RLS Test",
            )
            assert up_a.status_code in (200, 201), f"Storage upload failed: {up_a.text}"

            dl_b = client.get(
                f"{base}/storage/v1/object/resumes/{obj_path}",
                headers={"apikey": anon, "Authorization": f"Bearer {tok_b}"},
            )
            assert dl_b.status_code in (400, 403, 404), f"Storage RLS leak: User B got {dl_b.status_code}"

            # Clean up storage object
            client.delete(
                f"{base}/storage/v1/object/resumes/{obj_path}",
                headers=svc_headers,
            )

            print("[OK] Live Supabase Auth + PostgreSQL RLS + Private Storage dual-user isolation PASSED.")
            return 0
        finally:
            for uid in (uid_a, uid_b):
                if uid:
                    client.delete(f"{base}/auth/v1/admin/users/{uid}", headers=svc_headers)


if __name__ == "__main__":
    raise SystemExit(main())
