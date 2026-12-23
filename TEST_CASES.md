# CareerPath — Detailed Test Case Catalog

| Test ID | Module / Area | Case Description | Type | Verification Method |
| :--- | :--- | :--- | :--- | :--- |
| TC-01 | Health | `GET /api/v1/health` returns `{status: "ok", service: "careerpath-api"}` | Positive | `test_health_endpoint` |
| TC-02 | Auth | Missing/malformed/expired JWT rejected (`401`) on `/auth/me` | Negative / Security | `test_auth_rejects_missing_and_expired_tokens` |
| TC-03 | Profile & Isolation | Onboarding, profile update, AI consent toggle, and User A vs User B isolation | Functional / Security | `test_onboarding_profile_update_and_user_isolation` |
| TC-04 | Input Validation | Invalid graduation year / prep time rejected (`422`) | Negative | `test_onboarding_validation_rejects_invalid_values` |
| TC-05 | Resume & Isolation | Reject fake `.pdf` executable (`400`), upload real PDF/DOCX, JD analysis, draft edit, DOCX export, cross-user read blocked (`404`) | Functional / Security | `test_resume_upload_validation_analysis_draft_and_isolation` |
| TC-06 | LinkedIn & Interview | Completeness audit, draft generation/edit, Interview category filter, mock session, STAR evaluation | Functional | `test_linkedin_and_interview_modules` |
| TC-07 | Comm / GD / Aptitude / DSA / Progress | 30-day challenge + speech metrics + comparison, GD topics/attempt, Aptitude test, Programming completion, DSA notes, Progress dashboard | Functional | `test_communication_gd_aptitude_programming_dsa_and_progress` |
| TC-08 | Unauthenticated Access | Anonymous calls blocked (`401`) across all protected module routers | Negative / Security | `test_unauthenticated_access_blocked_across_all_modules` |
| TC-09 | Upload Extension & Comm Isolation | Reject `.exe`, >5 MB resume, cross-user speaking attempt read/delete blocked (`404`) | Negative / Security | `test_upload_rejects_oversized_and_bad_extensions_and_cross_user_comm_access` |
| TC-10 | Code Execution Sandbox | Coding submission returns `503` without `JUDGE0_API_URL`, executes safely with mocked Judge0 runner | Security / Mocked | `test_judge0_sandbox_submission_with_mocked_external_runner` |
| TC-11 | Media Magic Bytes & Stream Cap | Rejects `#!/bin/sh` spoofed `.m4a` (`400`) and >5 MB PDF stream (`413`) | Negative / Security | `test_media_upload_rejects_magic_byte_spoofing_and_oversize` |
| TC-12 | JSON Payload DoS Guard | Rejects >2 MB non-multipart JSON body (`413`) | Negative / Security | `test_large_json_payload_rejected_with_413` |
| TC-13 | Account Deletion Privacy | `DELETE /auth/account` deletes private local/storage files + profile, returns `503` in production if admin creds missing | Privacy / Security | `test_account_deletion_removes_local_files_and_requires_prod_creds` |
| TC-14 | GD FK & LinkedIn Delete | Invalid `topic_id` returns `404` (not `500`); `DELETE /linkedin/content/{id}` succeeds | Negative / Functional | `test_gd_invalid_topic_returns_404_and_linkedin_delete_works` |
| TC-15 | SQLi, UUID, Prompt Injection & Prod Docs | Parameterized SQLi returns empty `200`, invalid UUID `422`, control chars stripped, `ENVIRONMENT=production` hides `/docs` & `/redoc` | Negative / Security | `test_sqli_malformed_input_prompt_injection_and_prod_docs` |
| TC-16 | API Latency | Average latency of `/api/v1/health` + `/progress/dashboard` < 250 ms | Performance | `test_api_latency_benchmark_under_threshold` |
| TC-17 | Live Supabase Auth / RLS / Storage | Real dual-user signup/JWT, anon query blocked, User B blocked from reading/updating User A profile and downloading User A private storage resume | Live Integration | `backend/scripts/test_live_rls.py` |
| TC-18 | Frontend `apiClient` | Parses JSON payloads cleanly and raises typed `ApiError` with backend detail | Unit (Jest) | `frontend/__tests__/apiClient.test.ts` |
| TC-19 | Frontend UI Components | Accessible `AppButton` role/label, themed `CodeBlock`, `ErrorState` and `SuccessBanner` rendering | Component (Jest) | `frontend/__tests__/commonComponents.test.tsx` |
