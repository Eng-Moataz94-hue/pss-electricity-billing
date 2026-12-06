# PSS — نظام إدارة ومراقبة استهلاك الكهرباء والفواتير (IoT)

مشروع تخرج — جامعة إب، كلية الحاسبات، قسم علوم الحاسوب وتقنية المعلومات.
نظام يستقبل قراءات العدادات الذكية عبر MQTT، ويحسب الفواتير بالشرائح بدقة Decimal، ويدير التحصيل النقدي الموثق، والإنذارات والإشعارات، والشكاوى والصيانة، بصلاحيات دقيقة من قاعدة البيانات وعزل للموظفين بحسب المحطات.

## المعمارية
```
عدّاد ذكي (محاكي) ──MQTT──> وسيط Mosquitto ──> Consumer (Python) ──┐
                                                                  ├─> PostgreSQL (Supabase) ──> FastAPI ──> لوحة React (عربية RTL)
                       إدخال يدوي للقراءات ───────────────────────┘
```
- **backend/**: FastAPI + SQLAlchemy + Pydantic. صلاحيات بـpermission_code على كل مسار، JWT عبر Supabase Auth (يفشل مغلقًا).
- **mqtt-consumer/**: مستهلك مستقل + محاكي عدادات + قواعد تنبيه (صمت، انحدار) + فحص رسائل (معطوب/مكرر/متأخر).
- **web-dashboard/**: React + TypeScript + Tailwind + MUI، عربية RTL، تخزين UTC وعرض Asia/Aden، مبالغ Decimal.
- **قاعدة البيانات**: Supabase PostgreSQL، 33 جدولًا / 379 عمودًا / 93 FK (مرجعها القسم الحي في الوثيقة).

## التشغيل من الصفر على ويندوز
الخطوات الكاملة بالتفصيل في `project-docs/reference/demo-run.md` (قسم A4). **جُرّبت على نسخة مستنسخة جديدة بلا أي ملفات محلية: تثبيت المتطلبات ثم 90+22+41 اختبارًا خضراء وبناء نظيف.** الملخص:
1. ثبّت Python 3.12 وNode 20 LTS وMosquitto.
2. انسخ المشروع واملأ `.env` من `.env.example` (الأسماء فقط هناك؛ القيم من لوحة Supabase وبيئتك): `DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `SECRET_KEY`, وبقية المتغيرات بحسب الحاجة.
3. `powershell -ExecutionPolicy Bypass -File scripts\windows\00-setup.ps1`
4. `scripts\windows\start-all.bat` ثم افتح `http://localhost:5173`.
5. محاكاة عدادات: `scripts\windows\run-sim.bat stream --count 20 --interval 3`.

## الاختبارات
```
cd backend && python -m pytest tests -q        # 90 اختبارًا
cd mqtt-consumer && python -m pytest tests -q  # 22 اختبارًا
cd web-dashboard && npx vitest run             # 41 اختبارًا
```
الأرقام الفعلية الأخيرة وسيناريوهات الدورة المالية وIoT: `project-docs/06_TEST_REPORT.md`.

## حدود النظام (بصدق)
- زمن الطلب من بيئة التطوير ~1.3–2.3 ثانية لأن القاعدة سحابية بعيدة (حد شبكي؛ قلّلنا عدد الطلبات بالكاش والاستطلاع المدروس).
- لم يُختبر بحمل إنتاجي أو تزامن كثيف.
- الدفع نقدي/يدوي موثق فقط (لا بوابات إلكترونية).

## ما لم يُنفَّذ (بصراحة)
- تطبيق سياسات RLS (مقترحات موثقة في `database/schema/phase4_rls.sql` لم تُطبَّق بقرار مدرك).
- تطبيق المشترك Flutter (مسار منفصل لدى زميل؛ الباكند يخدمه حاليًا بـ`/auth/me` و`/notifications/me`، ونقاط المشترك الذاتية للفواتير/الاستهلاك مؤجلة لما بعد المناقشة).
- بوابات الدفع الإلكتروني، والفصل عن بُعد (meter_commands خارج النطاق التشغيلي).
- صيغة رسالة Acrel النهائية (المحاكي بصيغة موثقة عبر adapter قابل للتبديل).
- بنود مقترحة لم تُختر بعد: سجل التلاعب، دفاتر الإيصالات، قيود GL، الإعدادات، OTP (مرتبة في `project-docs/reference/requirements-coverage.md`).

## English (short)
PSS is a graduation-project electricity billing and IoT monitoring system: smart meters publish readings over MQTT to a Python consumer, a FastAPI backend computes slab-based invoices with Decimal precision and cash-payment allocation, and an Arabic RTL React dashboard (React + TS + Tailwind + MUI) manages stations, meters, tariffs, subscribers, alerts and reports with server-side RBAC and per-station scoping on Supabase PostgreSQL. Run steps, tests (90+22+41 green), honest limits and the not-implemented list are documented in `project-docs/`.

## التوثيق
ابدأ من `project-docs/00_START_HERE.md`. سجل القرارات في `03_DECISIONS.md` والمعلّق في `04_OPEN_ISSUES.md` وتسليم المشروع في `05_HANDOFF.md`.
