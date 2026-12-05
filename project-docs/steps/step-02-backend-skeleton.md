# الخطوة 02: هيكل البنية التحتية للـ Backend

## الهدف
بناء هيكل FastAPI الأساسي وفق معايير المشروع.

## ما نُفذ
- ✅ إنشاء `backend/app/main.py` مع FastAPI.
- ✅ إنشاء `backend/app/core/config.py` (Settings).
- ✅ إنشاء `backend/app/core/database.py` (SQLAlchemy engine).
- ✅ إنشاء `backend/app/schemas/`, `services/`, `repositories/`, `api/v1/`.
- ✅ إنشاء `backend/requirements.txt` و`backend/.env.example`.

## الملفات
- `backend/app/main.py`
- `backend/app/core/config.py`
- `backend/app/core/database.py`
- `backend/requirements.txt`

## الأوامر
- `uvicorn app.main:app`

## الاختبارات
- ✅ Health endpoint: HTTP 200 `{"status":"ok"}`.
- ✅ Stations endpoint: HTTP 200 `[]`.

## المشاكل
- تعذر الاتصال بقاعدة Supabase (مسجل في `04_OPEN_ISSUES.md`).
