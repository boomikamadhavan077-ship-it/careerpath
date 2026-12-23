# System Architecture

## Overview

CareerPath follows a strict three-tier architecture designed for security, modularity, and low-resource Windows 11 development:

1. **Mobile Client (`frontend/`):** React Native + Expo + TypeScript + Expo Router + React Native Paper. Handles UI, forms, local media recording, and secure token persistence (`expo-secure-store`). Never holds Supabase `service_role` keys or external AI API keys.
2. **Backend API (`backend/`):** Python FastAPI + Pydantic + SQLAlchemy. Validates Supabase JWTs, enforces user-level authorization, runs business logic and AI/ML pipelines, validates uploaded files, and coordinates async background tasks.
3. **Data & Auth Platform (`supabase/`):** Supabase Cloud provides PostgreSQL (with Row Level Security), Supabase Auth, and Private Storage buckets.

## Request Lifecycle (Protected Endpoint)

1. User authenticates via Supabase Auth in the Expo app and receives an access JWT + refresh token.
2. Mobile client sends `Authorization: Bearer <access_token>` to FastAPI.
3. FastAPI `get_current_user` dependency verifies the JWT signature/claims and extracts `user_id`.
4. Services query Supabase PostgreSQL scoped strictly to `user_id` (matching Postgres RLS policies).
5. FastAPI returns validated Pydantic JSON responses.
