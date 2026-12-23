# Windows 11 Setup & Android Testing Guide

## 1. Run Database Migrations in Supabase
Open your Supabase project's **SQL Editor** and run these files in order:
1. `supabase/migrations/0001_phase1_foundation.sql`
2. `supabase/migrations/0002_phase2_placement_core.sql`
3. `supabase/migrations/0003_phase3_communication_gd.sql`
4. `supabase/migrations/0004_phase4_learning.sql`
5. `supabase/migrations/0005_phase5_coding_sandbox.sql`

## 2. Configure `.env` Files
Run the guided setup & verification helper (or configure manually):
```powershell
backend\.venv\Scripts\python.exe backend\scripts\setup_env.py
backend\.venv\Scripts\python.exe backend\scripts\verify_supabase.py
```
- `backend/.env` holds `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`, `DATABASE_URL` (plus optional `LLM_API_URL`/`LLM_API_KEY`, `JUDGE0_API_URL`/`JUDGE0_API_KEY`, `ENVIRONMENT=development|production`).
- `frontend/.env` holds only public values: `EXPO_PUBLIC_SUPABASE_URL`, `EXPO_PUBLIC_SUPABASE_ANON_KEY`, and `EXPO_PUBLIC_API_URL=http://<YOUR_WINDOWS_LAN_IP>:8000` (or tunnel HTTPS URL).
- **Important:** Rotate database passwords and `service_role`/JWT keys in Supabase before publishing to production if they were ever pasted into dev logs.

## 3. Start Backend & Run Automated QA/Security Checks
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\ruff.exe check app tests
.\.venv\Scripts\bandit.exe -r app -ll
.\.venv\Scripts\pip-audit.exe -r requirements.txt
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 0.0.0.0 --port 8000
```
To run the live dual-user (`User A` vs `User B`) Supabase Auth + PostgreSQL RLS + Storage isolation check (requires live Supabase keys in `backend/.env`):
```powershell
backend\.venv\Scripts\python.exe backend\scripts\test_live_rls.py
```

## 4. Run Mobile App on Android via Expo Go
> Note: On Windows inside OneDrive folders, `frontend/package.json` runs `node scripts/patch-metro-onedrive.js` via `postinstall` so Metro watches Node/Expo paths reliably, and dependencies install cleanly with `npm install --legacy-peer-deps`.
```powershell
cd frontend
npm run typecheck
npm run lint
npm test -- --ci
npx expo start
```
Scan the QR code in **Expo Go** on your physical Android phone (on the same Wi-Fi network, or run `npx expo start --tunnel ngrok -c` + `backend\.venv\Scripts\python.exe backend\scripts\start_tunnel.py` across different networks).

## 5. Generate Android APK / Play Store AAB (EAS)
`frontend/app.json` configures minimal Android permissions (`RECORD_AUDIO`), app icon (`assets/icon.png`), adaptive icon (`assets/adaptive-icon.png`), splash screen (`assets/splash-icon.png`), and `versionCode: 1`.
```powershell
cd frontend
npm install -g eas-cli
eas login
eas build -p android --profile preview      # Generates installable APK
eas build -p android --profile production   # Generates Play Store AAB
```
