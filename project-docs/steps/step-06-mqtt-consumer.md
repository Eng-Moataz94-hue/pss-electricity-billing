# الخطوة 6: MQTT Consumer والمحاكي

تاريخ: 2026-12-05 22:54

## ما تم
- `mqtt-consumer/consumer/`: config, messages, adapters, parsers, validators, writers, pipeline, client.
- `simulator/simulator.py`: يولّد قراءات تجريبية مع علامة `test:true` وبادئة `SIM-`.
- الاختبارات: `mqtt-consumer/tests/test_consumer_pipeline.py` (18 اختبار ناجح).

## افتراضات غير مؤكدة
- صيغة رسالة Acrel الحقيقية غير مؤكدة، فالـ adapter عبارة عن تخطيط JSON قابل للضبط.
- قراءة بلا فترة فوترة مفتوحة تُوضع في quarantine ولا تُخزَّن.
- قراءة أقل من السابقة تُخزَّن مع `is_exceptional`.

## غير مُختبر فعلياً
- الـ writer والـ client لم يُجرَّبا على قاعدة بيانات أو broker حقيقيين (paho غير مثبت هنا).
