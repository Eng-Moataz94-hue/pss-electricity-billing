# تنفيذ فجوات الزملاء الست (G1–G6)

التاريخ: 2026-12-08 · الفرع: `arena/0d0c5b01-pss-electricity-billing` · أساس العمل: `61af0bd`
الحالة: **منفّذ ومُختبر محليًا** · لا DDL · لا RLS · لا WebSocket · لا Excel · لا حذف مادي · لا فصل تيار عن بعد.

---

## 1) ملاحظة أساسية عن الفرع (اقرأها أولًا)

الجلسة افتُتحت على فرع `arena/0d0c5b01-pss-electricity-billing` مأخوذ من الكوميت `988bba4`،
وهو **تاريخ منفصل تمامًا** (لا سلف مشترك) عن `arena/pre-defense-pack`، ولا يحتوي الواجهة ولا
الفوترة ولا الإنذارات (17 ملفًا فقط). لذلك:

- أُعيد ضبط الفرع على أساس المهمة الحقيقي `61af0bd` (بلا أي `--force`، والفرع لم يكن مرفوعًا أصلًا).
- أُنشئ فرع محلي احتياطي `backup/pre-realign-988bba4` للرجوع، ولم يُرفع.
- `988bba4` محفوظ على `origin/arena/f9310125-pss-electricity-billing`.
- كل الكوميتات أدناه مبنية على `61af0bd` فقط.

---

## 2) أرقام الاختبار قبل وبعد (الدليل)

| الحزمة | قبل (`61af0bd`) | بعد | الفرق |
|---|---|---|---|
| backend (`pytest`) | 148 | **171** | +23 |
| mqtt-consumer (`pytest`) | 34 | **34** | 0 (لم يُمس) |
| web-dashboard (`vitest`) | 42 | **88** | +46 |
| `tsc --noEmit` | نظيف | **نظيف** | — |
| `vite build` | ناجح | **ناجح** | — |

لا رقم انخفض. الأوامر:

```bash
cd backend && ../.venv/bin/python -m pytest tests -q
cd mqtt-consumer && ../.venv/bin/python -m pytest -q
cd web-dashboard && npx vitest run && npx tsc --noEmit && npx vite build
```

---

## 3) الفجوات واحدة واحدة

### G1 — شارة عدد التنبيهات المفتوحة في القائمة الجانبية
- **الملفات:** `web-dashboard/src/lib/alerts.ts` (دوال خالصة)، `src/lib/useOpenAlerts.ts` (استقصاء)،
  `src/App.tsx` (الشارة على بند «الإشعارات»)، `src/index.css` (`.sidebar-badge`).
- **السلوك:** استقصاء `GET /api/v1/alerts/?limit=200&is_resolved=false` كل `POLL_MS` (15 ثانية،
  ويتوقف عند إخفاء التبويب). الشارة لا تظهر عند صفر، وتظهر `200+` عند بلوغ حد الصفحة **بصدق**
  بدل ادعاء رقم نهائي غير معروف. تظهر فقط لمن يملك `alerts.view`.
- **الدليل:** لقطة `screens/g1-g2-dashboard.png` — شارة `2` بجانب بند الإشعارات.
- الاختبارات: `src/lib/alerts.test.ts` (5).

### G2 — بطاقة «آخر القراءات الواردة» في الرئيسية
- **الملفات:** `src/lib/incoming.ts`، `src/pages/Dashboard.tsx`، `src/index.css`.
- **السلوك:** استقصاء كل **10 ثوانٍ** (لا WebSocket) عبر `LATEST_READINGS_POLL_MS`.
  وسم المصدر صريح: `mqtt → «MQTT (محاكٍ)»`، `manual → «إدخال يدوي»`، غير ذلك `«غير معروف»`.
  الدالة `sourceClaimsRealDevice()` تثبّت قاعدة الصدق (لا تُرجع true أبدًا حاليًا).
- **إصلاح ضمني:** التواريخ الفارغة/غير الصالحة كانت تنتج `NaN` في المقارنة فتُفسد الترتيب؛
  الآن `sortTimestamp()` يعاملها كالأقدم (0). اكتشفه الاختبار نفسه.
- **الدليل:** `screens/g2-latest-readings.png` — الصفوف تظهر «MQTT (محاكٍ)» وصف واحد «إدخال يدوي»،
  ووسم «الاستقصاء كل 10 ثانية — بلا WebSocket».
- الاختبارات: `src/lib/incoming.test.ts` (8).

### G3 — نافذة «تفاصيل العداد»
- **Backend (قراءة فقط، بلا DDL):**
  - `GET /api/v1/meters/{id}/detail` بصلاحية `meters.view` (موجودة) — `app/api/v1/meters.py`,
    `app/services/meter_service.py::detail`, `app/schemas/reading.py::MeterDetailOut`.
  - `ReadingOut` صار يعرض `voltage_ua`, `current_ia`, `power_factor` المخزّنة فعلًا (أو `null`).
  - `stored_fields_missing` يسمّي كل حقل فارغ في القاعدة ليُعرض «غير متوفر» بدل اختلاق قيمة.
  - **لا** أطوار B/C ولا `phase_loss` — المخطط يخزّن طورًا واحدًا؛ واختبار يمنع ظهور أي رمز منها.
- **Frontend:** `src/components/MeterDetailDialog.tsx` + `src/lib/meterDetail.ts`، وزر «تفاصيل»
  في كل صف بشاشة العدادات. يعرض: الموديل، اسم IoT، النوع، CT/PT، آخر ظهور، حالة الاتصال (نافذة
  360 ثانية)، RSSI، الريلاي، والقيم الكهربائية مع وحدة القياس، ومصدر القراءة.
  `trimDecimal()` تقصّر أصفار Decimal نصًا (`231.4000000000 → 231.4`) بلا float.
- **الدليل:** `screens/g3-meters-detail.png` — 231.4 V / 5.62 A / 0.97، وملاحظة «حقول غير مخزّنة…».
- الاختبارات: backend `test_g3_meter_detail.py` (6)، frontend `meterDetail.test.ts` (7) + DOM (2).

### G4 — تبويب «حسابات العدادات» في شاشة الفواتير
- **Backend (قراءة فقط، بلا DDL):** `GET /api/v1/invoices/meter-accounts` بصلاحية `invoices.view`
  (`app/api/v1/billing.py`, `app/services/meter_account_service.py`, `app/schemas/reading.py::MeterAccountOut`).
  لكل اشتراك: الاستهلاك غير المفوتر (مجموع `consumed_kwh` للقراءات بلا فاتورة؛ الملغاة لا تحجب)،
  والقيمة التقديرية عبر **نفس محرك الشرائح** `compute_invoice` (لا تكرار للاحتساب المالي)،
  والمتأخرات والمسدد والمطلوب كلها `Decimal` وتُعاد نصوصًا.
  الإصدار تبقى على المسار الموجود `POST /invoices/issue` — لا مسار إصدار جديد.
  عند غياب التعرفة/الشرائح: `estimated_amount = null` مع `estimation_unavailable_reason` واضح.
- **Frontend:** `src/components/MeterAccountsTab.tsx` + `src/lib/meterAccounts.ts`، وتبويبان
  «الفواتير / حسابات العدادات» في `InvoicesPage.tsx`. زر «إصدار فاتورة» لكل صف يستدعي المسار
  الموجود مباشرة بمعرّف الاشتراك/الفترة/القراءة.
- **الدليل:**
  - لقطة `screens/g4-meter-accounts.png` — 4 حسابات، تقدير 2,300 و2,600 ريال، متأخرات 1,600،
    مسدد 1,000، مطلوب 1,600، ومجاميع أعلى التبويب.
  - طلب حقيقي في المتصفح: `POST /api/v1/invoices/issue` (تحقق في اختبار DOM).
- الاختبارات: backend `test_g4_meter_accounts.py` (9 على SQLite حقيقية برسم بياني كامل)،
  frontend `meterAccounts.test.ts` (5) + DOM (2).

### G5 — إضافات التقارير
- **Backend (قراءة فقط):** أُضيفت إلى `/reports/details` نفسها (بلا مسار جديد):
  - `collection_rate`: المحصّل ÷ المستحق بنص عشري (`"38.46"`)، و`null` عند عدم وجود مستحق (بلا قسمة على صفر).
  - `consumption_by_box`: `SUM(consumed_kwh)` حسب صندوق التوزيع (`LEFT JOIN distribution_boxes`)،
    والعداد غير المربوط يظهر بصندوق `—`.
  - `alerts_summary`: عدّ حسب نوع التنبيه × الحالة (`open`/`resolved`).
  - دوال خالصة `collection_rate()` و`alert_summary()` + اختبار يثبت أن كل SQL للقراءة فقط.
- **Frontend:** بطاقة «نسبة التحصيل»، جدول «الاستهلاك حسب صندوق التوزيع»، جدول
  «ملخص التنبيهات حسب النوع والحالة» في `ReportsPage.tsx` + `src/lib/reportExtras.ts`.
- **الدليل:** `screens/g5-reports.png` (38.46%) و`screens/g5-reports-bottom.png` (الجدولان).
- الاختبارات: backend `test_g5_report_additions.py` (8)، frontend `reportExtras.test.ts` (5).

### G6 — زر «تسجيل فحص» في صف التنبيه
- **الملفات:** `src/pages/AlertsPage.tsx` + `src/lib/maintenance.ts`.
- **السلوك:** يستدعي **المسار الموجود** `POST /api/v1/maintenance/` بصلاحية `maintenance.manage`
  الموجودة (بلا مسار أو صلاحية جديدة). يظهر بجانب «تم الحل»، ولا يغيّر حالة التنبيه — الحل يبقى
  خطوة صريحة منفصلة. لأن `notes` إلزامية في الخادم، تُبنى ملاحظة عربية من نص التنبيه إن تُركت فارغة.
- **الدليل (تشغيل حقيقي في المتصفح):**
  - الطلب: `POST /api/v1/maintenance/` بجسم
    `{"meter_id":"53db…","action_type":"فحص ميداني","notes":"فُحص العداد ميدانيًا وأُعيد تشغيل وحدة الاتصال."}`
  - الاستجابة: **HTTP 201** مع `maintenance_id` و`executed_by_user_id` و`executed_at`.
  - لقطتان: `screens/g6-alerts-inspection.png` (النافذة) و`screens/g6-inspection-saved.png` (النجاح).
- الاختبارات: `src/lib/maintenance.test.ts` (5).

---

## 4) ما الذي работает فعلًا وما الذي اختُبر محليًا فقط (تقرير صادق)

**ثبت بتشغيل حي في متصفح Chromium حقيقي (لقطات في `screens/`):**
- الشارة الدورية (G1)، بطاقة القراءات كل 10 ثوانٍ مع وسم المصدر (G2)، نافذة تفاصيل العداد (G3)،
  تبويب حسابات العدادات ومجاميعه (G4)، نسبة التحصيل والجدولان (G5)، وتوفير سجل فحص بـ201 (G6).
- **صفر أخطاء** console/pageerror/requestfailed في كل جولات التصوير الخمس.

**حدود لا بد من قولها:**
1. المتصفح عمل ضد **باكند تجريبي محلي**: قواعد SQLite في الذاكرة معرّفة بنفس النماذج،
   واستبدال حدودتين فقط (`get_db` و`get_auth_context`) في سكربت عرض غير مُتعقَّب (`.demo/`، مستبعد من Git).
   **لم يُتصل بأي قاعدة Supabase حية** ولم يُكتب أي صف فيها. البيانات في اللقطات بيانات عرض مصطنعة.
2. SQL تقارير `build()` لهجة PostgreSQL أصلًا؛ في العرض المحلي فقط استُبدل
   `(timezone('Asia/Aden', …))::date` بـ`date(…)` عبر حزمة `.demo`. **كود التطبيق لم يتغير**،
   لكن التشغيل ضد PostgreSQL الحقيقي لم يُعَد في هذه الجلسة (الاختبارات تستخدم SQL مُلتقطًا).
3. `GET /meters/{id}/detail` و`GET /invoices/meter-accounts` و`/reports/details` لم تُختبر ضد القاعدة
   الحية؛ اختُبرت باختبارات وحدة/تكامل SQLite محلية.
4. الرمز `action_type = "فحص ميداني"` قيمة نصية حرة (لا قائمة مغلقة في القاعدة) — نفس نهج المشروع.
5. لا توجد لقطات «قبل» للشاشات المعدّلة؛ اللقطات كلها بعد التنفيذ.

---

## 5) مطابقة الخطوط الحمراء

| القاعدة | الالتزام |
|---|---|
| لا DDL / لا كتابة على القاعدة الحية | ✅ لا يوجد أي ALTER/CREATE/INSERT على قاعدة حية؛ المسارات الجديدة قراءة فقط |
| لا RLS، لا OTP، لا GL، لا settings جديدة، لا rate limiting، لا Flutter | ✅ لم تُمس |
| لا فصل تيار عن بعد | ✅ لم يُضف أي أمر عداد |
| لا Excel | ✅ التصدير الموجود CSV فقط ولم يُوسَّع |
| لا حذف مادي | ✅ لا حذف في أي مسار جديد |
| المبالغ Decimal | ✅ كل مبالغ G4/G5 نصوص Decimal؛ والجمع في الواجهة بـ`sumDecimalStrings` (BigInt) |
| UTC وتخزين/عرض Asia/Aden | ✅ كما هو في الموجود؛ لا تغيير |
| صلاحيات عبر `permission_code` الموجودة | ✅ `meters.view`، `invoices.view`، `reports.view`، `alerts.view`، `maintenance.manage` — بلا رموز جديدة |
| لا CDN | ✅ لا إضافة شبكية؛ jsdom/testing-library من npm فقط (تطوير) |
| صدق العرض (SIM-*) | ✅ وسم mqtt يُعلَن «محاكٍ»؛ والغائب «غير متوفر»؛ ولا أطوار B/C |

---

## 6) تغييرات ثانوية مشروعة
- `web-dashboard/vite.config.ts`: `allowedHosts` لنطاقات المعاينة + وسيط `/api` للتطوير
  حتى لا يستدعي المتصفح `localhost` (المتطلب البيئي). **لا أثر على بناء الإنتاج.**
- `web-dashboard/src/lib/api.ts`: `BASE` صار `""` افتراضيًا (مسار نسبي عبر الوسيط) بدل
  `http://localhost:8000` الصريح؛ و`VITE_API_URL` يظل يعمل كما هو عند النشر المنفصل.
- `web-dashboard/package.json`: إضافة `jsdom` و`@testing-library/react|dom` كتبعيات تطوير
  لاختبارات DOM الحقيقية.
- `.gitignore`: استثناء مجلد العرض المحلي `.demo/`.
