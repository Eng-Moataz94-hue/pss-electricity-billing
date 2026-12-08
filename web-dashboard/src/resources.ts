export type Row = Record<string, unknown>;

export interface Field { name: string; label: string; type?: "text" | "number"; required?: boolean }
export interface RowAction {
  label: string; path: (row: Row) => string; permission: string;
  fields?: Field[]; show?: (row: Row) => boolean;
}
export interface Column { key: string; label: string; kind?: "money" | "date" | "bool" }

export interface ResourceConfig {
  slug: string; title: string; endpoint: string; permission: string; idKey: string;
  columns: Column[];
  create?: { path: string; permission: string; label: string; fields: Field[] };
  actions?: RowAction[];
}

export const RESOURCES: ResourceConfig[] = [
  { slug: "stations", title: "المحطات", endpoint: "/api/v1/stations/", permission: "network.view", idKey: "station_id",
    columns: [{ key: "station_code", label: "الرمز" }, { key: "station_name", label: "الاسم" }, { key: "city", label: "المدينة" }, { key: "access_status", label: "الحالة" }] },
  { slug: "areas", title: "المناطق", endpoint: "/api/v1/areas/", permission: "network.view", idKey: "area_id",
    columns: [{ key: "area_code", label: "الرمز" }, { key: "area_name", label: "الاسم" }, { key: "is_active", label: "فعّالة", kind: "bool" }] },
  { slug: "boxes", title: "صناديق التوزيع", endpoint: "/api/v1/distribution-boxes/", permission: "network.view", idKey: "box_id",
    columns: [{ key: "box_code", label: "الرمز" }, { key: "neighborhood", label: "الحي" }, { key: "street_address", label: "العنوان" }] },
  { slug: "tariffs", title: "التعرفات", endpoint: "/api/v1/tariffs/", permission: "tariffs.view", idKey: "tariff_id",
    columns: [{ key: "tariff_code", label: "الرمز" }, { key: "tariff_name", label: "الاسم" }, { key: "fixed_fee_1phase", label: "رسم ثابت (1 فاز)", kind: "money" }, { key: "fixed_fee_3phase", label: "رسم ثابت (3 فاز)", kind: "money" }, { key: "is_active", label: "فعّالة", kind: "bool" }] },
  { slug: "subscribers", title: "المشتركون", endpoint: "/api/v1/subscribers/", permission: "subscribers.view", idKey: "subscriber_id",
    columns: [{ key: "subscriber_code", label: "الرمز" }, { key: "full_name", label: "الاسم" }, { key: "primary_mobile", label: "الجوال" }, { key: "occupancy_type", label: "نوع الإشغال" }] },
  { slug: "subscriptions", title: "الاشتراكات", endpoint: "/api/v1/subscriptions/", permission: "subscribers.view", idKey: "subscription_id",
    columns: [{ key: "account_number", label: "رقم الحساب" }, { key: "phase_type", label: "الأطوار" }, { key: "opening_balance", label: "الرصيد الافتتاحي", kind: "money" }, { key: "status", label: "الحالة" }] },
  { slug: "meters", title: "العدادات", endpoint: "/api/v1/meters/", permission: "meters.view", idKey: "meter_id",
    columns: [{ key: "meter_serial", label: "الرقم التسلسلي" }, { key: "meter_model", label: "الموديل" }, { key: "ct_ratio", label: "CT" }, { key: "relay_status", label: "الريلاي" }, { key: "status", label: "الحالة" }, { key: "last_seen_at", label: "آخر ظهور", kind: "date" }] },
  { slug: "periods", title: "فترات الفوترة", endpoint: "/api/v1/billing-periods/", permission: "billing.view", idKey: "period_id",
    columns: [{ key: "period_code", label: "الرمز" }, { key: "period_name", label: "الاسم" }, { key: "start_date", label: "من", kind: "date" }, { key: "end_date", label: "إلى", kind: "date" }, { key: "status", label: "الحالة" }] },
  { slug: "readings", title: "القراءات", endpoint: "/api/v1/readings/", permission: "readings.view", idKey: "reading_id",
    columns: [{ key: "meter_id", label: "العداد" }, { key: "previous_reading_kwh", label: "السابقة" }, { key: "current_reading_kwh", label: "الحالية" }, { key: "consumed_kwh", label: "المستهلك kWh" }, { key: "reading_source", label: "المصدر" }, { key: "is_exceptional", label: "استثنائية", kind: "bool" }, { key: "recorded_at", label: "التاريخ", kind: "date" }],
    create: { path: "/api/v1/readings/manual", permission: "readings.manual_entry", label: "إدخال قراءة يدوية",
      fields: [{ name: "meter_id", label: "معرّف العداد", required: true }, { name: "current_reading_kwh", label: "القراءة الحالية", type: "number", required: true }] } },
  { slug: "invoices", title: "الفواتير", endpoint: "/api/v1/invoices/", permission: "invoices.view", idKey: "invoice_id",
    columns: [{ key: "invoice_number", label: "رقم الفاتورة" }, { key: "consumed_kwh", label: "kWh" }, { key: "total_amount", label: "الإجمالي", kind: "money" }, { key: "due_date", label: "الاستحقاق", kind: "date" }, { key: "status", label: "الحالة" }],
    create: { path: "/api/v1/invoices/issue", permission: "invoices.issue", label: "إصدار فاتورة",
      fields: [{ name: "subscription_id", label: "معرّف الاشتراك", required: true }, { name: "period_id", label: "معرّف الفترة", required: true }, { name: "reading_id", label: "معرّف القراءة", required: true }] },
    actions: [{ label: "إلغاء", permission: "invoices.void", path: (r) => `/api/v1/invoices/${r.invoice_id}/void`,
      fields: [{ name: "void_reason", label: "سبب الإلغاء", required: true }], show: (r) => r.status === "issued" }] },
  { slug: "receipt-books", title: "دفاتر الإيصالات", endpoint: "/api/v1/receipt-books/", permission: "payments.view", idKey: "book_id",
    columns: [{ key: "series_code", label: "السلسلة" }, { key: "from_no", label: "من" }, { key: "to_no", label: "إلى" }, { key: "last_used_no", label: "آخر رقم مستخدم" }, { key: "status", label: "الحالة" }, { key: "issued_at", label: "صدر في", kind: "date" }],
    create: { path: "/api/v1/receipt-books/", permission: "payments.record", label: "إصدار دفتر إيصالات",
      fields: [{ name: "station_id", label: "معرّف المحطة", required: true }, { name: "user_id", label: "معرّف المحصل", required: true }, { name: "series_code", label: "رمز السلسلة", required: true }, { name: "from_no", label: "من رقم", type: "number", required: true }, { name: "to_no", label: "إلى رقم", type: "number", required: true }] } },
  { slug: "payments", title: "المدفوعات (نقدًا)", endpoint: "/api/v1/payments/", permission: "payments.view", idKey: "payment_id",
    columns: [{ key: "receipt_number", label: "رقم السند" }, { key: "amount_paid", label: "المبلغ", kind: "money" }, { key: "overpayment_credit", label: "رصيد زائد", kind: "money" }, { key: "payment_method", label: "الطريقة" }, { key: "paid_at", label: "التاريخ", kind: "date" }],
    create: { path: "/api/v1/payments/cash", permission: "payments.record", label: "تسجيل دفعة نقدية",
      fields: [{ name: "invoice_id", label: "معرّف الفاتورة", required: true }, { name: "amount_paid", label: "المبلغ", type: "number", required: true }, { name: "sender_name", label: "اسم الدافع" }] } },
  { slug: "complaints", title: "الشكاوى", endpoint: "/api/v1/complaints/", permission: "complaints.view", idKey: "complaint_id",
    columns: [{ key: "ticket_number", label: "رقم التذكرة" }, { key: "complaint_type", label: "النوع" }, { key: "description", label: "الوصف" }, { key: "status", label: "الحالة" }, { key: "created_at", label: "التاريخ", kind: "date" }],
    create: { path: "/api/v1/complaints/", permission: "complaints.manage", label: "شكوى جديدة",
      fields: [{ name: "station_id", label: "معرّف المحطة", required: true }, { name: "complaint_type", label: "النوع", required: true }, { name: "description", label: "الوصف", required: true }] },
    actions: [{ label: "تغيير الحالة", permission: "complaints.manage", path: (r) => `/api/v1/complaints/${r.complaint_id}/status`,
      fields: [{ name: "new_status", label: "الحالة الجديدة (in_progress, resolved, closed, rejected)", required: true }], show: (r) => r.status !== "closed" && r.status !== "rejected" }] },
  { slug: "issues", title: "الأعطال الفنية", endpoint: "/api/v1/technical-issues/", permission: "issues.view", idKey: "issue_id",
    columns: [{ key: "issue_category", label: "التصنيف" }, { key: "severity_level", label: "الخطورة" }, { key: "status", label: "الحالة" }, { key: "created_at", label: "التاريخ", kind: "date" }] },
  { slug: "maintenance", title: "الصيانة", endpoint: "/api/v1/maintenance/", permission: "maintenance.view", idKey: "maintenance_id",
    columns: [{ key: "action_type", label: "الإجراء" }, { key: "notes", label: "ملاحظات" }, { key: "executed_at", label: "التاريخ", kind: "date" }] },
  { slug: "reports", title: "التقارير", endpoint: "/api/v1/reports/summary", permission: "reports.view", idKey: "id", columns: [] },
    { slug: "tamper-ledger", title: "سجل التلاعب", endpoint: "/api/v1/tamper-ledger/", permission: "alerts.view", idKey: "ledger_id",
    columns: [{ key: "entity_name", label: "الكيان" }, { key: "action_type", label: "الإجراء" }, { key: "current_hash", label: "بصمة السلسلة" }, { key: "created_at", label: "التاريخ", kind: "date" }] },
{ slug: "alerts", title: "الإنذارات", endpoint: "/api/v1/alerts/", permission: "alerts.view", idKey: "alert_id",
    columns: [{ key: "alert_type", label: "النوع" }, { key: "severity", label: "الخطورة" }, { key: "message", label: "الرسالة" }, { key: "is_resolved", label: "محلولة", kind: "bool" }, { key: "created_at", label: "التاريخ", kind: "date" }],
    actions: [{ label: "تم الحل", permission: "alerts.manage", path: (r) => `/api/v1/alerts/${r.alert_id}/resolve`,
      fields: [{ name: "resolution_note", label: "ملاحظة" }], show: (r) => !r.is_resolved }] },
  { slug: "users", title: "إدارة المستخدمين", endpoint: "/api/v1/users/", permission: "users.view", idKey: "user_id",
    columns: [{ key: "username", label: "اسم المستخدم" }, { key: "full_name", label: "الاسم" }, { key: "user_type", label: "النوع" }, { key: "status", label: "الحالة" }] },
  { slug: "roles", title: "مصفوفة الأدوار والصلاحيات", endpoint: "/api/v1/rbac/roles", permission: "settings.manage", idKey: "role_id",
    columns: [{ key: "role_code", label: "رمز الدور" }, { key: "role_name", label: "الاسم" }] },
];

/** Convert form strings into a JSON body: numbers for number fields, empty optionals dropped. */
export function buildBody(fields: Field[], values: Record<string, string>): Record<string, unknown> {
  const body: Record<string, unknown> = {};
  for (const f of fields) {
    const v = (values[f.name] ?? "").trim();
    if (v === "") continue;
    body[f.name] = f.type === "number" ? Number(v) : v;
  }
  return body;
}

export function missingRequired(fields: Field[], values: Record<string, string>): string[] {
  return fields.filter((f) => f.required && !(values[f.name] ?? "").trim()).map((f) => f.label);
}
