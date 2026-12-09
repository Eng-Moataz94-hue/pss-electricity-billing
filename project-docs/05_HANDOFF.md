# تسليم الجلسة التالية (Handoff)

آخر تحديث: **2026-12-08** — فجوات الزملاء الست (G1–G6) منفّذة ومختبرة على فرع
`arena/0d0c5b01-pss-electricity-billing`، أساس `61af0bd`، سبعة كوميتات.

---

## 1) أين نقف الآن

| البند | الحالة |
|---|---|
| G1 شارة التنبيهات في القائمة الجانبية | ✅ منفّذ + مُختبَر + لقطة |
| G2 «آخر القراءات الواردة» (10 ثوانٍ، بلا WebSocket) | ✅ منفّذ + مُختبَر + لقطة |
| G3 «تفاصيل العداد» (المخزّن فقط) | ✅ منفّذ + مُختبَر + لقطة |
| G4 «حسابات العدادات» + `GET /invoices/meter-accounts` | ✅ منفّذ + مُختبَر + لقطة |
| G5 نسبة التحصيل + الاستهلاك حسب الصندوق + ملخص التنبيهات | ✅ منفّذ + مُختبَر + لقطتان |
| G6 «تسجيل فحص» على `POST /maintenance/` | ✅ منفّذ + **201 حقيقي** + لقطتان |

**الاختبارات (الدليل الكامل):** باكند **171/171** · محاكي **34/34** · واجهة **88/88** ·
`tsc` نظيف · `build` ناجح. الأساس قبل العمل 148/34/42 — **لا رقم انخفض**.
التفاصيل: `steps/day8/peer-gaps-execution.md` و`06_TEST_REPORT.md`.

**الأوامر:**
```bash
cd backend && ../.venv/bin/python -m pytest tests -q
cd mqtt-consumer && ../.venv/bin/python -m pytest -q
cd web-dashboard && npx vitest run && npx tsc --noEmit && npx vite build
```

---

## 2) ما لم يُثبت بعد (اقرأه قبل أي ادعاء في الدفاع)

1. **لا تحقق على PostgreSQL/Supabase الحقيقي** للمسارات الثلاثة الجديدة. كل ما أُثبت هو
   اختبارات SQLite محلية + عرض حي على باكند عرض محلي ببيانات مصطنعة. لو سُئلت «هل جُرِّب على
   القاعدة الحية؟» فالجواب **لا**.
2. **اللقطات ليست من البيئة المنشورة.** لا يوجد أي دليل بصري من
   `pss-dashboard-gamma.vercel.app` / `pss-backend-beus.onrender.com`.
3. **اختبارات DOM** تعمل بـ`jsdom` وتحتاج Chromium للقطات — واللقطات أُخذت فعلًا من متصفح حقيقي،
   لكن سكربت التصوير نفسه خارج المستودع (في `/tmp`)، فاللقطات أرشيف لا اختبار متكرر.
4. **الـ MQTT ما زال محاكيًا** (`SIM-*`). الواجهة تقول ذلك صراحة «MQTT (محاكٍ)» ولا يجوز تغييرها.

---

## 3) الخطوة التالية المقترحة (بالأولوية)

1. **فتح PR واحد** من هذا الفرع إلى `arena/pre-defense-pack` — المالك يراجع ويدمج، لا الوكيل.
2. **تشغيل سريع على القاعدة الحية** لثلاث نقاط فقط، قراءة فقط بلا كتابة:
   `GET /api/v1/meters/{id}/detail`، `GET /api/v1/invoices/meter-accounts?only_unbilled=true`،
   `GET /api/v1/reports/details`. الهدف: التأكد أن `(timezone(...))::date` و`LEFT JOIN` تعمل كما في PostgreSQL.
3. **جولة لقطات على النشر** إن بقي وقت قبل التجميد (2026-12-10 20:00).

---

## 4) ملاحظات تشغيل مهمة (لا تُنسى)

- **`api.ts`:** `BASE` صار `""` افتراضيًا ويعتمد على وسيط Vite (`/api` → `VITE_DEV_PROXY_TARGET`
  أو `localhost:8000`). النشر المنفصل **يجب** أن يضبط `VITE_API_URL` صراحة.
- **`vite.config.ts`:** `allowedHosts` لنطاقات المعاينة + الوسيط. لا أثر على بناء الإنتاج.
- **`package.json`:** `jsdom` و`@testing-library/*` تبعيات تطوير فقط — لا تُشحن للمستخدم.
- **`.demo/`** مستبعد في `.gitignore`: ليس جزءًا من التطبيق ولا من الاختبارات.
- **الفرع الأصلي `988bba4`** تاريخ منفصل بلا ملفات المشروع؛ أُعيد الضبط على `61af0bd` بلا force،
  واحتياطي محلي `backup/pre-realign-988bba4`، والأصل محفوظ على `origin/arena/f9310125-pss-electricity-billing`.

---

## 5) خطوط حمراء سارية (لم تُمس في هذا العمل)

لا DDL · لا كتابة على القاعدة الحية · لا RLS · لا فصل تيار عن بعد · لا Excel · لا OTP ·
لا GL · لا شاشة إعدادات جديدة · لا rate limiting · لا Flutter · لا حذف مادي · لا CDN ·
المبالغ `Decimal` دائمًا · UTC تخزينًا و`Asia/Aden` عرضًا · الصلاحيات عبر `permission_code`
الموجودة فقط (`meters.view`, `invoices.view`, `reports.view`, `alerts.view`, `maintenance.manage`).

**عمليات حية معلَّقة بانتظار «موافق» من المالك — لا تُنفَّذ من بيئة التطوير:**
`database/seeds/one_time_meters_manage_company_employee.sql`، `phase9_subscriber_self.sql`،
`scripts/demo_reset.sql`، `demo-seed.bat` / `demo-reset.bat`.

---

## 6) فهرس وثائق هذه الموجة

- `steps/day8/peer-gaps-execution.md` — التفصيل الكامل: كل فجوة، ملفاتها، سلوكها، دليلها، وحدودها.
- `steps/day8/screens/` — 8 لقطات حقيقية (G1/G2، G3، G4، G5 ×2، G6 ×2، الرئيسية).
- `02_PROGRESS_LOG.md` · `03_DECISIONS.md` · `04_OPEN_ISSUES.md` · `06_TEST_REPORT.md` — محدَّثة بنفس التاريخ.
