# 5-C المستهلك والمحاكي (تجربة جافة، بلا كتابة)
الوكيل: PSS development | 2026-12-06 01:20
تشغيل: python -m consumer --dry-run مع الوسيط الحقيقي والقاعدة الحية (SELECT فقط) ومحاكي بـ6 سيناريوهات. قبل وبعد في القاعدة: meter_readings 5، alerts 0، notifications 0 (لم يتغير شيء).
| السيناريو | المتوقع | الفعلي (dry-run) |
|---|---|---|
| قراءة عادية (4 عدادات SIM-*) | تُحفظ | 4 × WOULD WRITE (stored) |
| مكررة | لا تتكرر | stored مرة + skipped_duplicate |
| متأخرة بتوقيت أقدم | قرار موثّق | rejected: out_of_order |
| جهاز غير معروف | تُعزل | rejected: unknown_meter |
| تالفة/ناقصة (3 أنواع) | تُرفض بسجل | rejected × 3 + سطر في consumer-events.jsonl |
| أقل من السابقة | استثنائية + إنذار | WOULD WRITE exceptional + alert high reading_regression |
| عداد صامت | إنذار + غير متصل | لم يُختبر (يحتاج كتابة حية: G5a/G5b) |
**خلل حي وُجد وأُصلح**: SQL في find_meter كان يعيد العمود باسم coalesce فيفشل بـNoSuchColumnError. اختبارات المستودعات الوهمية لم تكتشفه. أُصلح بـAS is_feeder_meter. كذلك أُضيف حارس يمنع انهيار المستهلك من رسالة واحدة.
اختبارات: consumer 22 passed in 0.10s ، backend 89 passed, 2 warnings in 1.53s ، vitest Tests 39 passed (39).
