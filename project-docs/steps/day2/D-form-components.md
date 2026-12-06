# اليوم 2 - المرحلة D: مكونات النماذج المشتركة
المساعد: PSS development agent. التاريخ: 2026-12-06 00:09

## ما بُني (بلا شاشات بعد)
- components/FormDialog.tsx (D1/D2/D6): حوار موحد — عنوان، حقول، حفظ معطّل أثناء الإرسال مع مؤشر، إلغاء، إغلاق بعد النجاح (تديره الشاشة). أنواع الحقول: text وcode (محاذاة LTR) وnumber وmoney (يُخزَّن ويُرسَل نصًا، لا float) وselect (ثابت أو محمَّل من الـAPI) وswitch وdate. عرض الخطأ تحت الحقل.
- components/Notifier.tsx (D4): Snackbar نجاح/خطأ موحد؛ إعادة تحميل القائمة مسؤولية الشاشة بعد نجاح الحفظ.
- lib/errors.ts (D3): mapServerError — 422 إلى أخطاء حقول من details، 409 إلى "الكود مستخدم من قبل" عند تمريرها، 403 "ليست لديك صلاحية"، 5xx رسالة عامة، غير ApiError "تعذر الاتصال".
- lib/api.ts: ApiError يحمل details الآن، وerrorText يقرأ message من جسم الخادم أيضًا.
- D5: الإخفاء عبر hasPermission (من /auth/me) — موجود ومختبَر.

## الدليل
- vitest: 17/17 ناجح (10 جديدة لـerrors وhasPermission). tsc نظيف.
