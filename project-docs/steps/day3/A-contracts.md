# 3-A العقود
الوكيل: PSS development | 2026-12-06 01:03
- الفترات: /api/v1/billing-periods. فريدة: period_code.
- المشتركون: subscriber_code, primary_mobile, national_id_or_cr, user_id.
- الاشتراكات: account_number. العدادات: meter_serial, security_seal_no.
- مغذٍّ + اشتراك = 409 (مُتحقق حيًا). نهاية<=بداية = 409. إعادة فتح فترة مغلقة = 409 (من الكود).
- away_since يُضبط ويُمسح من الخادم عند is_away_mode (مُتحقق حيًا).
- المستهلك يبحث عن العداد بـ meter_serial أو iot_device_name.
