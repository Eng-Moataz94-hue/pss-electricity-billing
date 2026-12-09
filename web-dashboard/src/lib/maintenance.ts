// G6: «تسجيل فحص» من صف التنبيه — يبني جسم POST /api/v1/maintenance/ الموجود.
// لا مسار جديد ولا DDL: الصلاحية maintenance.manage كما هي، والحقول المطلوبة فقط
// (meter_id, action_type, notes) مع ربط التنبيه بالعداد دون تغيير حالة التنبيه.
export const INSPECTION_ACTION_TYPE = "فحص ميداني";

export interface AlertForMaintenance {
  alert_id: string;
  meter_id: string;
  alert_type: string;
  message: string;
}

export interface MaintenanceBody {
  meter_id: string;
  action_type: string;
  notes: string;
}

/**
 * جسم الطلب: notes إلزامية (min_length=1) — لذلك نبني ملاحظة عربية واضحة من نص التنبيه
 * إن لم يكتب المستخدم شيئًا. لا نُرسل حقولًا غير مطلوبة لتقليل سطح الخطأ.
 */
export function maintenanceBody(alert: AlertForMaintenance, note: string): MaintenanceBody {
  const trimmed = note.trim();
  const fallback = `فحص ميداني بسبب تنبيه ${alert.alert_type}: ${alert.message}`.slice(0, 900);
  return {
    meter_id: alert.meter_id,
    action_type: INSPECTION_ACTION_TYPE,
    notes: trimmed || fallback,
  };
}

/** هل يمكن تسجيل فحص لهذا التنبيه؟ يحتاج عدادًا معروفًا + صلاحية. */
export function canRecordInspection(canManage: boolean, alert: { meter_id?: string | null }): boolean {
  return canManage && !!alert.meter_id;
}
