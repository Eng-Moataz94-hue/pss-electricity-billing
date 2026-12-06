# 5-A / 5-B بيئة التشغيل والوسيط
الوكيل: PSS development | 2026-12-06 01:20
- لا Mosquitto مثبّت افتراضيًا هنا. نزّلت حزم Ubuntu الرسمية (mosquitto 2.0.11 وتبعياتها) وفككتها محليًا دون صلاحيات root (حوالي 2 ميجابايت مفكوكة)، وشغّلت وسيطًا حقيقيًا على 127.0.0.1:1883.
- مصادقة: allow_anonymous false + ملف كلمات مرور. المستخدم pss_mqtt، وكلمة المرور مولَّدة في .local-secrets/mqtt-password.txt (git-ignored، لم تُطبع).
- اختبار الوسيط (5-B2): الاتصال بلا كلمة مرور = "Connection Refused: not authorised"؛ ناشر→مشترك على meters/+/readings وصلت الرسالة.
- demo-run.md وسكربتات scripts/windows مكتوبة (غير مُجرَّبة على ويندوز). تحقق git: .local-secrets مستثنى بسطر 31 من .gitignore.
- paho-mqtt 2.2.0 مثبّت وفي requirements.txt. واجهة paho 1.x و2.x كلتاهما مدعومة في الكود.
