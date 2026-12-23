# CareerPath — Defect & Remediation Report

**Audit & Verification Date:** 2026-12-22

---

## 1. Remediated Findings

| Defect ID | Severity | Summary of Defect | Fix Applied | Verification Evidence |
| :--- | :--- | :--- | :--- | :--- |
| **C-02** | CRITICAL | `DELETE /api/v1/auth/account` left orphaned resumes and audio/video files in Storage buckets | Added storage cleanup for `resumes`, `audio-recordings`, and `video-recordings` + fail-closed `503` guard in `production` without admin keys | `test_account_deletion_removes_local_files_and_requires_prod_creds` (**PASSED**) |
| **H-01** | HIGH | Password reset screen did not parse incoming deep-link recovery tokens (`careerpath://reset-password`) | Added `Linking.useURL()` handler exchanging PKCE `code` (`exchangeCodeForSession`) or hash/query tokens (`setSession`) in `reset-password.tsx` | `tsc --noEmit` & `eslint .` (**0 errors**) |
| **H-02** | HIGH | Missing re-authentication for account deletion, no in-app Password Change UI, and no Privacy screen | Added password re-auth modal, Password Update form, and linked `app/modules/privacy.tsx` from Onboarding & Profile | `tsc --noEmit`, `eslint .`, `npx expo export --platform android` (**PASS**) |
| **H-03** | HIGH | `validate_media_upload` inspected file extension only (no magic bytes) | Added `_has_valid_audio_magic` and `_has_valid_video_magic` signature validation | `test_media_upload_rejects_magic_byte_spoofing_and_oversize` (**PASSED**) |
| **H-04** | HIGH | Communication screen lacked audio playback despite backend `getMediaUrl` endpoint | Added `useAudioPlayer` / `useAudioPlayerStatus` playback controls for local previews and signed remote URLs + 30-day scrollable chips | `tsc --noEmit` & Android bundle export (**PASS**) |
| **H-05** | HIGH | Unbounded `await file.read()` buffered large uploads in RAM; missing global JSON limit & client timeout | Added 64 KB chunked `read_upload_with_limit`, 2 MB HTTP JSON middleware (`413`), and `AbortController` timeouts (`20s`/`45s`) in `apiClient.ts` | `test_media_upload_rejects_magic_byte_spoofing_and_oversize`, `test_large_json_payload_rejected_with_413` (**PASSED**) |
| **H-06** | HIGH | Missing `ruff`, `bandit`, `pip-audit`, `jest`, `eslint`, live RLS test, and CI workflow | Installed all tools, added negative/perf/Jest tests, added `test_live_rls.py`, added `.github/workflows/ci.yml` | All automated checks & live RLS passed |
| **M-01 / M-02** | MEDIUM | Unwired Resume Delete, LinkedIn schedule/delete, Interview Mock UI, Aptitude timer/examples/history, Web `File` upload | Wired all 5 screens and added Web `FormData` `File` forwarding in `modules.service.ts` | `tsc --noEmit`, `eslint .`, Android bundle (**PASS**) |
| **M-03** | MEDIUM | `create_gd_attempt` raised `500` on invalid `topic_id` FK | Added explicit `GDTopic` lookup returning `404` | `test_gd_invalid_topic_returns_404_and_linkedin_delete_works` (**PASSED**) |
| **M-04** | MEDIUM | Optional LLM prompts lacked `<untrusted_input>` delimiters & output validation | Added `sanitize_untrusted_text`, delimiters, and `_validate_llm_output` in `llm_provider.py` & `resume_service.py` | `test_sqli_malformed_input_prompt_injection_and_prod_docs` (**PASSED**) |
| **M-05** | MEDIUM | DSA 2D visualiser had 4 patterns; `codeBox` duplicated across screens | Added `Tree BFS` & `DP Table` modes + accessibility labels; extracted `<CodeBlock />` | `tsc --noEmit`, Jest `CodeBlock` test (**PASSED**) |
| **M-07** | MEDIUM | Live PostgreSQL RLS + Storage isolation unverified across 2 real accounts | Created and ran `backend/scripts/test_live_rls.py` against Supabase | **PASSED** (`User A` vs `User B` isolated) |
| **M-08** | MEDIUM | `app.json` missing explicit icon/splash assets, `versionCode`, and minimal permissions | Generated release PNGs in `frontend/assets/`, set `versionCode: 1` & `RECORD_AUDIO` | `npx expo export --platform android` (**PASS**) |
| **L-02 / L-03 / L-05** | LOW | Prod `/docs` always exposed, pytest/ruff noise, `create_app()` cached module settings at import | Made `create_app()` fetch `get_settings()` dynamically, added `pyproject.toml`, deduplicated `parseApiResponse` & `CodeBlock` | `test_sqli_malformed_input_prompt_injection_and_prod_docs`, `pytest -v` (**PASSED**) |

---

## 2. Open Operational Action Required Before Release

| Item ID | Severity | Status | Action Required by Owner |
| :--- | :--- | :--- | :--- |
| **C-01** | **CRITICAL (Operational)** | **Open — Manual Rotation Required** | During earlier dev troubleshooting, the Supabase database password and legacy `service_role` JWT were pasted in chat. Rotate the Supabase DB password (`Project Settings -> Database`) and rotate API keys (`Project Settings -> API Keys`) in Supabase Dashboard before shipping a public Play Store build. |
| **M-06** | **MEDIUM (Environment)** | **Expected Fallback Active** | Install `ffmpeg` on server PATH and `faster-whisper` if automatic on-server speech transcription without `transcript_override` is desired. |
| **L-01** | **LOW (Tooling)** | **Observed (`38` transitive npm audit notices)** | `npm audit` after installing `jest` / `eslint` devDependencies reports `38` (`21 moderate`, `17 high`) transitive notices in Expo/Jest/ESLint CLI tooling; Python runtime `pip-audit` has **0 known CVEs**. |
