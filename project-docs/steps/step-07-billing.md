# الخطوة 7: الفوترة والدفع اليدوي (نقدي)

تاريخ: 2026-12-05 22:54

## ما تم
- النماذج: billing_periods, meter_readings, invoices, payments, payment_allocations (مطابقة للقاعدة الحية).
- `services/billing_calculator.py`: حساب الشرائح (Decimal) والرسوم الثابتة (1-phase/3-phase) والخصم، والإجمالي لا ينزل تحت صفر.
- القراءة اليدوية: تتطلب فترة فوترة مفتوحة، وتطبق ct_ratio، وتعلّم القراءة الأقل من السابقة كاستثنائية.
- الفاتورة: واحدة لكل قراءة، مع إمكانية الإلغاء (لا تُلغى المدفوعة).
- الدفع: واجهة PaymentProvider مع CashProvider فقط (لا بوابة دفع حقيقية). دفع جزئي، تجاوز الدفع يُسجَّل كـ overpayment_credit، وسلسلة hash لكل دفعة (tamper_chain_hash).
- المسارات: /billing-periods, /readings, /invoices, /payments.
- الصلاحيات المقترحة: database/seeds/phase7_permissions.sql (غير مطبقة).
- الاختبارات: test_phase7_billing.py و test_phase7_payments.py.

## حدود
- لا قطع عن بعد، ولا دفع إلكتروني.
- لم يُجرَّب على قاعدة حية. استمرار حالة الفاتورة (paid/partially_paid) يعتمد على قيم status غير موثقة بقائمة مغلقة (انظر 04_OPEN_ISSUES).
