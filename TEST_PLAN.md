# CareerPath — Master QA & Security Test Plan

**Version:** 1.0.0  
**Date:** 2026-12-22  
**Target Stack:** React Native (Expo SDK 58 / TypeScript / Expo Router) + Python FastAPI + Supabase PostgreSQL / Auth / Private Storage / RLS  

---

## 1. Objectives & Scope
1. Verify all 9 core CareerPath modules and authentication/profile lifecycle end-to-end.
2. Validate OWASP MASVS / MASTG / API Security Top 10 protections, multi-tenant user isolation (`User A` vs `User B`), upload hardening, and private storage cleanup on account deletion.
3. Verify code quality, static security analysis (`bandit`, `ruff`, `eslint`), dependency vulnerability posture (`pip-audit`), TypeScript type safety (`tsc --noEmit`), Android bundle compilation, and CI readiness.

---

## 2. Test Levels & Entry/Exit Criteria

| Test Level | Tooling / Method | Scope | Exit Criteria |
| :--- | :--- | :--- | :--- |
| **Backend Functional & Negative** | `pytest` + `httpx.ASGITransport` (`sqlite:///:memory:`) | Auth, Onboarding, Profile, Consent, Resume Analyser, LinkedIn, Interview (STAR + Mock), Communication, GD, Aptitude, Programming, DSA, Progress | 100% test pass rate, zero unexpected `500` errors |
| **Live Supabase Auth, RLS & Storage** | `backend/scripts/test_live_rls.py` against live Supabase Cloud | Real dual-user JWTs (`User A` vs `User B`), PostgreSQL RLS policies on `profiles`, private bucket isolation on `resumes` | Anon & cross-user reads/writes/downloads strictly blocked |
| **Static Analysis & Vulnerability Scan** | `ruff`, `bandit -r app -ll`, `pip-audit`, `eslint` | Python backend (`backend/app`, `backend/tests`), TypeScript/React Native (`frontend/app`, `frontend/src`) | 0 Ruff lint errors, 0 Medium/High Bandit issues, 0 known Python CVEs, 0 ESLint errors |
| **Frontend Unit & Component** | `tsc --noEmit`, `jest` + `@testing-library/react-native` | Strict TypeScript compilation, `apiClient` parsing/errors, accessible UI components (`AppButton`, `CodeBlock`, `ErrorState`, `SuccessBanner`) | 0 TypeScript errors, 100% Jest pass rate |
| **Android Bundle Compilation** | `npx expo export --platform android` | Verify Metro resolves all modules & release PNG assets (`icon.png`, `adaptive-icon.png`, `splash-icon.png`) | Clean Android bundle output |

---

## 3. Environment & Explicit Limitations
- **Host Environment:** Windows 11 laptop, Python 3.14 (`backend/.venv`), Node.js v22, Supabase Cloud (`mpwdyxujzzuwtwnwhmhh.supabase.co`).
- **Mocked / Optional External Dependencies:**
  - `JUDGE0_API_URL` is unconfigured in local dev/CI; code execution endpoint is verified both for fail-closed `503` (never running untrusted code on FastAPI) and full submission/result handling via a mocked HTTP Judge0 transport (`test_judge0_sandbox_submission_with_mocked_external_runner`).
  - `ffmpeg` and `faster-whisper` are not installed on host PATH; Communication audio/video analysis verifies upload, magic bytes, signed URL / local fallback, `transcript_override`, WPM/filler/grammar feedback, and permanent deletion cleanly.
