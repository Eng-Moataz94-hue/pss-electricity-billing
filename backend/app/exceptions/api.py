class PSSException(Exception):
    status_code = 500
    code = "internal_error"
    message = "حدث خطأ غير متوقع"


class UnauthorizedError(PSSException):
    status_code = 401
    code = "unauthorized"
    message = "بيانات الدخول غير صحيحة أو انتهت الجلسة"


class ForbiddenError(PSSException):
    status_code = 403
    code = "forbidden"
    message = "لا تملك صلاحية تنفيذ هذا الإجراء"


class NotFoundError(PSSException):
    status_code = 404
    code = "not_found"
    message = "السجل المطلوب غير موجود"


class ConflictError(PSSException):
    status_code = 409
    code = "conflict"
    message = "العملية تتعارض مع حالة السجل"


class DependencyUnavailableError(PSSException):
    status_code = 503
    code = "dependency_unavailable"
    message = "الخدمة الخارجية غير متاحة حاليًا"
