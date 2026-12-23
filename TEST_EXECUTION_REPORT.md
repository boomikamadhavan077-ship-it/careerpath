# CareerPath — Test Execution Report

**Execution Date:** 2026-12-22  
**Tester / Automation:** Executed directly against workspace (`backend/`, `frontend/`, Supabase Cloud)

---

## 1. Execution Summary

| Suite / Tool | Command | Outcome | Observed Result & Scope |
| :--- | :--- | :--- | :--- |
| **Backend Automated Suite** | `backend\.venv\Scripts\python.exe -m pytest -v` | **PASS** | **16 passed in 6.26s** (`0` failed, `0` skipped; SQLite `:memory:` DB, local storage fallback, mocked Judge0 HTTP transport) |
| **Python Linter** | `backend\.venv\Scripts\ruff.exe check app tests` | **PASS** | **All checks passed!** (`0` errors across `app/` and `tests/`; `E501` and `tests/*` `S105` configured in `pyproject.toml`) |
| **Python SAST Security** | `backend\.venv\Scripts\bandit.exe -r app -ll` | **PASS** | **0 Medium/High issues identified** across `4,540` lines of code (`2` Low-severity findings below `-ll` threshold) |
| **Python Dependency CVE Audit** | `backend\.venv\Scripts\pip-audit.exe -r backend\requirements.txt` | **PASS** | **No known vulnerabilities found** |
| **Live Supabase Auth, RLS & Storage** | `backend\.venv\Scripts\python.exe backend\scripts\test_live_rls.py` | **PASS** | Created 2 live confirmed test users (`User A` vs `User B`), verified anon `profiles` access returns `[]`, verified `User B` blocked from reading/updating `User A`'s `profiles` row, verified `User B` blocked from downloading `User A`'s private `resumes` object, and cleaned up both test accounts |
| **Frontend TypeScript Check** | `cd frontend; npm run typecheck` (`tsc --noEmit`) | **PASS** | **0 errors** |
| **Frontend ESLint Check** | `cd frontend; npm run lint` (`eslint .`) | **PASS** | **0 errors** (`4` warnings: 3 `react-hooks/incompatible-library` on `react-hook-form`'s `watch()`, 1 `import/first` in `__tests__/apiClient.test.ts`; `react-hooks/set-state-in-effect` disabled in `eslint.config.js` for standard async `useEffect` data loaders) |
| **Frontend Unit & Component Tests** | `cd frontend; npm test -- --ci` (`jest --ci`) | **PASS** | **2 passed suites, 5 passed tests in 25.425s** (`__tests__/apiClient.test.ts` with mocked `supabase` module, `__tests__/commonComponents.test.tsx` with `PaperProvider`) |
| **Android Production Bundle Export** | `npx expo export --platform android` | **PASS** | Compiled `1,469` modules cleanly into Android Hermes bytecode (`4.3 MB` `.hbc` + `27` assets; exported to scratch directory and cleaned up) |

---

## 2. Detailed Backend Pytest Results (`16 / 16` Passed)
1. `tests/test_all_modules.py::test_resume_upload_validation_analysis_draft_and_isolation` — **PASSED**
2. `tests/test_all_modules.py::test_linkedin_and_interview_modules` — **PASSED**
3. `tests/test_all_modules.py::test_communication_gd_aptitude_programming_dsa_and_progress` — **PASSED**
4. `tests/test_auth_and_profile.py::test_auth_rejects_missing_and_expired_tokens` — **PASSED**
5. `tests/test_auth_and_profile.py::test_onboarding_profile_update_and_user_isolation` — **PASSED**
6. `tests/test_auth_and_profile.py::test_onboarding_validation_rejects_invalid_values` — **PASSED**
7. `tests/test_health.py::test_health_endpoint` — **PASSED**
8. `tests/test_negative_and_perf.py::test_media_upload_rejects_magic_byte_spoofing_and_oversize` — **PASSED**
9. `tests/test_negative_and_perf.py::test_large_json_payload_rejected_with_413` — **PASSED**
10. `tests/test_negative_and_perf.py::test_account_deletion_removes_local_files_and_requires_prod_creds` — **PASSED**
11. `tests/test_negative_and_perf.py::test_gd_invalid_topic_returns_404_and_linkedin_delete_works` — **PASSED**
12. `tests/test_negative_and_perf.py::test_sqli_malformed_input_prompt_injection_and_prod_docs` — **PASSED**
13. `tests/test_negative_and_perf.py::test_api_latency_benchmark_under_threshold` — **PASSED**
14. `tests/test_security_and_judge0.py::test_unauthenticated_access_blocked_across_all_modules` — **PASSED**
15. `tests/test_security_and_judge0.py::test_upload_rejects_oversized_and_bad_extensions_and_cross_user_comm_access` — **PASSED**
16. `tests/test_security_and_judge0.py::test_judge0_sandbox_submission_with_mocked_external_runner` — **PASSED**

---

## 3. Explicitly Unexecuted / External Constraints
- **Physical Device End-to-End Interactive Tap Walkthrough:** While Metro Android bundling (`1,469` modules) and live Supabase RLS passed automatically, final interactive manual walkthrough across all screens on the user's physical Android phone (`Expo Go` or EAS APK) should be performed alongside live Wi-Fi/tunnel testing.
- **FFmpeg & Whisper Auto-Transcription:** Host Windows environment does not have `ffmpeg` on `PATH`; Communication module uses `transcript_override` fallback until `ffmpeg` + `faster-whisper` are installed.
- **Live Judge0 Sandbox:** Unconfigured (`JUDGE0_API_URL=""`), verified fail-closed (`503`) and mocked integration (`200`).
