# شغله من مجلد المشروع: python test_db.py
# يقرأ DATABASE_URL من ملف .env ويختبر الاتصال بدون طباعة أي سر.
import os, sys
from pathlib import Path
env = Path(".env")
if env.exists():
    for line in env.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
url = os.environ.get("DATABASE_URL", "")
if not url:
    sys.exit("DATABASE_URL غير موجود في .env")
print("host:", url.split("@")[-1].split("/")[0])
try:
    import psycopg2
except ImportError:
    sys.exit("نفذ أولا: python -m pip install psycopg2-binary")
try:
    c = psycopg2.connect(url, connect_timeout=15)
    cur = c.cursor()
    cur.execute("select count(*) from information_schema.tables where table_schema='public'")
    print("OK - عدد الجداول في public:", cur.fetchone()[0])
    c.close()
except Exception as e:
    print("FAILED:", type(e).__name__, str(e).split("\n")[0][:200])
