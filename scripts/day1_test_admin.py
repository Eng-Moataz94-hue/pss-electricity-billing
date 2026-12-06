"""Create or remove the TEST admin account (live DB). NOT RUN without explicit approval.

Usage:
  python scripts/day1_test_admin.py apply    --password-file PATH
  python scripts/day1_test_admin.py rollback

Reads connection settings from ../.env (never prints values). Rows touched, exactly three:
  1 auth.users (Supabase Auth Admin API), 1 public.users, 1 public.user_roles.
Tag: users.username = 'test_admin'.
"""
import argparse, io, os, secrets, sys, hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for line in io.open(os.path.join(ROOT, ".env"), encoding="utf-8-sig"):
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

import httpx, psycopg

EMAIL = "test.admin@example.com"
USERNAME = "test_admin"
PHONE = "+000000000001"
BASE = os.environ["SUPABASE_URL"].rstrip("/")
SRK = os.environ["SUPABASE_SERVICE_ROLE_KEY"]
DB = os.environ["DATABASE_URL"].replace("postgresql+psycopg://", "postgresql://")
H = {"apikey": SRK, "Authorization": "Bearer " + SRK, "Content-Type": "application/json"}


def find_auth_user():
    r = httpx.get(BASE + "/auth/v1/admin/users", headers=H, params={"per_page": 200}, timeout=30)
    r.raise_for_status()
    for u in r.json().get("users", []):
        if u.get("email") == EMAIL:
            return u["id"]
    return None


def apply(pw_file):
    password = io.open(pw_file, encoding="utf-8").read().strip()
    assert len(password) >= 6, "password too short"
    with psycopg.connect(DB, connect_timeout=20) as pre:
        if pre.execute("select 1 from public.users where username=%s", (USERNAME,)).fetchone():
            sys.exit("already exists: nothing done")
    if find_auth_user():
        sys.exit("auth user already exists: nothing done")
    r = httpx.post(BASE + "/auth/v1/admin/users", headers=H, timeout=30, json={
        "email": EMAIL, "password": password, "email_confirm": True,
        "user_metadata": {"full_name": "Test Admin", "tag": "test_admin"}})
    if r.status_code not in (200, 201):
        sys.exit(f"auth create failed: HTTP {r.status_code}")
    uid = r.json()["id"]
    try:
        with psycopg.connect(DB, connect_timeout=20) as conn:
            with conn.transaction():
                conn.execute(
                    "insert into public.users (user_id, username, password_hash, full_name, phone, user_type,"
                    " is_super_admin, failed_login_attempts, status) values (%s,%s,%s,%s,%s,%s,true,0,'active')",
                    (uid, USERNAME, hashlib.sha256(secrets.token_bytes(32)).hexdigest(), "Test Admin", PHONE, "employee"))
                conn.execute(
                    "insert into public.user_roles (user_id, role_id) select %s, role_id from public.roles"
                    " where role_code='system_admin'", (uid,))
                n = conn.execute("select count(*) from public.user_roles where user_id=%s", (uid,)).fetchone()[0]
                assert n == 1, "system_admin role missing"
    except Exception:
        httpx.delete(BASE + f"/auth/v1/admin/users/{uid}", headers=H, timeout=30)
        raise
    print("created: auth.users=1 public.users=1 public.user_roles=1")


def rollback():
    with psycopg.connect(DB, connect_timeout=20) as conn:
        with conn.transaction():
            row = conn.execute("select user_id from public.users where username=%s", (USERNAME,)).fetchone()
            if row:
                conn.execute("delete from public.user_roles where user_id=%s", (row[0],))
                conn.execute("delete from public.users where user_id=%s and username=%s", (row[0], USERNAME))
    uid = find_auth_user()
    if uid:
        httpx.delete(BASE + f"/auth/v1/admin/users/{uid}", headers=H, timeout=30).raise_for_status()
    print("rolled back (only the test_admin rows)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["apply", "rollback"])
    ap.add_argument("--password-file")
    a = ap.parse_args()
    apply(a.password_file) if a.mode == "apply" else rollback()
