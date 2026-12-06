# الخطوة 8: الشكاوى والأعطال والصيانة والإنذارات والإشعارات والتقارير

تاريخ: 2026-12-05 22:59

## ما تم
- النماذج المطابقة للقاعدة الحية: complaints, technical_issues, maintenance_records, alerts, notifications, ticket_status_history.
- المسارات: /complaints, /technical-issues, /maintenance, /alerts, /notifications/me, /reports/summary.
- انتقالات حالة التذاكر (قرار مشروع، لا توجد قائمة مغلقة في القاعدة): open -> in_progress -> resolved -> closed، مع rejected. كل تغيير يُسجَّل في ticket_status_history.
- الإنذار يُحلّ مرة واحدة. الإشعارات مقصورة على المستخدم صاحبها.
- الصلاحيات المقترحة: database/seeds/phase8_permissions.sql (غير مطبقة).
- الاختبارات: tests/test_phase8_ops.py.

## حدود
- لا يوجد توليد تلقائي للإنذارات من القراءات (قاعدة الكشف غير محددة بعد)، الإنذارات تُنشأ يدويًا عبر API.
- الإشعارات تُقرأ فقط (لا يوجد مُرسِل SMS/push).
- التقارير: ملخص واحد (/reports/summary) فقط.
