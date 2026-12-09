"""بيئة الاختبارات: السماح بترجمة PostgreSQL JSONB إلى JSON على SQLite.

اختبارات التكامل تبني المخطط على SQLite في الذاكرة، وعمود
invoices.slabs_breakdown نوعه JSONB (PostgreSQL فقط). هذا الـshim يجعل
SQLAlchemy يترجم JSONB إلى JSON عندما تكون اللهجة SQLite، حتى تنجح
اختبارات G4 التسعة في أي بيئة نظيفة. لا أثر له على كود التطبيق ولا على
قاعدة PostgreSQL الحية؛ يعمل داخل pytest فقط.
"""
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.ext.compiler import compiles


@compiles(JSONB, "sqlite")
def _jsonb_as_json_on_sqlite(element, compiler, **kw):  # pragma: no cover
    return "JSON"
