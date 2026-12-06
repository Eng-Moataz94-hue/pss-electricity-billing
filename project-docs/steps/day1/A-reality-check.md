# اليوم 1 - المرحلة A: التحقق من الواقع
المساعد: PSS development agent. التاريخ: 2026-12-05 23:33

| الاختبار | المتوقع | الفعلي | ملاحظة |
|---|---|---|---|
| backend pytest | 79 | 79 ناجح | شُغّل فعليًا |
| mqtt-consumer pytest | 18 | 18 ناجح | |
| web-dashboard tsc | نظيف | نظيف | |
| web-dashboard vitest | 7 | 7 ناجح | |

Python 3.10.12، Node v22.23.5.

متغيرات ناقصة أو فارغة في .env (أسماء فقط): SUPABASE_JWT_SECRET (التحقق عبر /auth/v1/user)، VITE_API_URL (أُنشئ web-dashboard/.env محليًا)، MQTT_USERNAME، MQTT_PASSWORD.
