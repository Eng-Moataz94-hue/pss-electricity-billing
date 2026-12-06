// دالة واحدة تحوّل استجابة الخادم إلى رسائل عربية مربوطة بالحقول (D3).
import { ApiError } from "./api";

export interface MappedError {
  formMessage: string;
  fieldErrors: Record<string, string>;
}

export interface MapOptions {
  // عند 409 على إنشاء يحمل كودًا: رسالة "الكود مستخدم" بدل الرسالة العامة.
  duplicateMessage?: string;
  // عند 409 ليس تكرارًا (تعارض حالة): رسالة مخصصة لسياق الشاشة.
  conflictMessage?: string;
}

export function mapServerError(err: unknown, opts: MapOptions = {}): MappedError {
  if (err instanceof ApiError) {
    if (err.status === 422) {
      const fieldErrors: Record<string, string> = {};
      for (const d of err.details ?? []) {
        if (d.field && !(d.field in fieldErrors)) fieldErrors[d.field] = "قيمة غير صالحة أو حقل مطلوب";
      }
      return {
        formMessage: Object.keys(fieldErrors).length ? "تحقق من الحقول المحددة" : err.message,
        fieldErrors,
      };
    }
    if (err.status === 409) return { formMessage: opts.conflictMessage ?? opts.duplicateMessage ?? "تعارض: السجل موجود أو حالته لا تسمح", fieldErrors: {} };
    if (err.status === 403) return { formMessage: "ليست لديك صلاحية لهذا الإجراء", fieldErrors: {} };
    if (err.status === 401) return { formMessage: "انتهت الجلسة، سجّل الدخول من جديد", fieldErrors: {} };
    if (err.status >= 500) return { formMessage: "خطأ في الخادم، حاول لاحقًا", fieldErrors: {} };
    return { formMessage: err.message, fieldErrors: {} };
  }
  return { formMessage: "تعذر الاتصال بالخادم", fieldErrors: {} };
}
