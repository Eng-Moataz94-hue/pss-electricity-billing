# اليوم 2 - المرحلة B: بيانات الأساس (نُفذت بعد "موافق" المستخدم)
المساعد: PSS development agent. التاريخ: 2026-12-06 00:22

التنفيذ: POST عبر API بتوكن test_admin، بالترتيب، لا SQL مباشر. القراران المفوَّضان: التعرفة عامة (station_id=NULL) وpricing_type="tiered".

## الصفوف السبعة وUUIDs (من استجابات POST، ومطابقة بـSELECT قراءة فقط)
1. stations: aedfced1-6ef2-4760-b8a8-608089f7b9d5 — IBB-01 "محطة إب المركزية"، إب، active.
2. areas: 0e386dcb-4709-4107-a68c-f64de1f03411 — IBB-01-A01 "منطقة المشائخ"، is_active=true.
3. distribution_boxes: b2ef16f3-5418-4b58-82b9-c0aa3dc442e1 — IBB-01-A01-B01، "حي المشائخ"، AAAC-70.
4. tariffs: 6228ea5e-3cbe-456e-8e18-1dec50e5cf23 — IBB-HOME-2026، tiered، عامة (station_id=NULL)، is_active=true، effective_from=2026-01-01.
5. slabs[0]: 58cf0223-5413-459c-bd31-5d8e8c05475c — [0,200) × 30.
6. slabs[1]: de4ed057-9df0-441f-9056-e2e5bde4fe96 — [200,400) × 55.
7. slabs[2]: 971c38f5-6ecb-4ce5-b060-071592cb77f0 — [400,NULL) × 90.

## B4 التحقق
- GET لكل مورد: stations=1، areas=1، boxes=1، tariffs=1، slabs=3 (كلها 200).
- SELECT قراءة فقط على القاعدة الحية: نفس الصفوف والقيم، والـUUIDs مطابقة لاستجابات POST.
- لقطات اللوحة الأربع: screens/data-*.png.

## B5 التكرار المرفوض
- POST محطة ثانية بنفس الكود IBB-01: الاستجابة الفعلية 409 {"code":"conflict","message":"العملية تتعارض مع حالة السجل"} — رفض واضح، لا 500.

## ملاحظة
هذه السجلات لا تُحذف ماديًا من التطبيق (عدا الشرائح)؛ ستبقى بيانات عرض للمناقشة كما اتُّفق.
