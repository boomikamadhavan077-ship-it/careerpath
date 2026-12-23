# API Documentation

Base URL: `/api/v1` (Bearer JWT required on all endpoints except `/api/v1/health`).  
Interactive Swagger docs are served at `GET /docs` in development and disabled automatically when `ENVIRONMENT=production`.  
Request body guards: JSON requests > 2 MB return `413`; resume/audio/video multipart uploads stream in 64 KB chunks with strict 5 MB / 25 MB / 50 MB limits (`413` on overflow) and magic-byte validation (`400` on signature mismatch).

- **Health & Auth:**
  - `GET /api/v1/health`
  - `GET /api/v1/auth/me`
  - `DELETE /api/v1/auth/account` — deletes Supabase Storage files, Postgres profile/module records, and Supabase Auth user (`503` in production if admin keys missing)
- **Profile:**
  - `GET /api/v1/profile`, `POST /api/v1/profile/onboarding`, `PATCH /api/v1/profile`, `PATCH /api/v1/profile/consent`
- **Resume Analyser:**
  - `POST /api/v1/resume/upload`, `GET /api/v1/resume/files`, `POST /api/v1/resume/analyse`, `GET /api/v1/resume/analyses`, `GET /api/v1/resume/analyses/{id}`, `PATCH /api/v1/resume/analyses/{id}/draft`, `GET /api/v1/resume/analyses/{id}/download`, `DELETE /api/v1/resume/{id}`
- **LinkedIn:**
  - `POST /api/v1/linkedin/profile`, `GET /api/v1/linkedin/profile`, `POST /api/v1/linkedin/generate`, `GET /api/v1/linkedin/content`, `PATCH /api/v1/linkedin/content/{id}`, `DELETE /api/v1/linkedin/content/{id}`
- **Interview:**
  - `GET /api/v1/interview/questions`, `POST /api/v1/interview/mock`, `POST /api/v1/interview/mock/{id}/answer`, `POST /api/v1/interview/project-practice`, `GET /api/v1/interview/history`
- **30-Day Communication:**
  - `GET /api/v1/communication/challenge`, `GET /api/v1/communication/days/{day}`, `POST /api/v1/communication/attempts`, `GET /api/v1/communication/attempts`, `GET /api/v1/communication/attempts/{id}`, `GET /api/v1/communication/attempts/{id}/media-url`, `DELETE /api/v1/communication/attempts/{id}`
- **Group Discussion:**
  - `GET /api/v1/gd/topics`, `POST /api/v1/gd/attempts` (returns `404` if `topic_id` does not exist), `GET /api/v1/gd/attempts`
- **Aptitude:**
  - `GET /api/v1/aptitude/categories`, `GET /api/v1/aptitude/topics`, `GET /api/v1/aptitude/topics/{id}/formula-sheet`, `GET /api/v1/aptitude/questions`, `POST /api/v1/aptitude/tests/submit`, `GET /api/v1/aptitude/history`
- **Programming & Sandbox:**
  - `GET /api/v1/programming/languages`, `GET /api/v1/programming/modules`, `POST /api/v1/programming/modules/{id}/complete`, `GET /api/v1/programming/problems`, `POST /api/v1/programming/submissions`, `GET /api/v1/programming/submissions`
- **DSA:**
  - `GET /api/v1/dsa/topics`, `PATCH /api/v1/dsa/progress/{topic_id}`
- **Progress:**
  - `GET /api/v1/progress/dashboard`, `GET /api/v1/progress/activity`, `POST /api/v1/progress/goals`, `PATCH /api/v1/progress/goals/{id}`
