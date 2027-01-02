"""Sets up the database the first time the website starts on a server.

If the tables don't exist yet, it runs unigreen_mysql.sql (tables + sample data),
skipping the CREATE DATABASE / USE lines because the host already gives us a
database. If the tables are already there, it does nothing, so your real data
is never wiped.

    python seed.py
"""
import re

from sqlalchemy import inspect

from database import engine

SKIP = re.compile(r"^\s*(DROP\s+DATABASE|CREATE\s+DATABASE|USE)\b", re.I)


def statements(sql):
    sql = "\n".join(l for l in sql.splitlines() if not l.strip().startswith("--"))
    for part in sql.split(";\n"):
        part = part.strip().rstrip(";").strip()
        if part and not SKIP.match(part):
            yield part


def main():
    if inspect(engine).has_table("users"):
        print("seed.py: tables already exist, nothing to do.")
        return
    if engine.dialect.name != "mysql":
        print("seed.py: not MySQL, skipping (the app creates empty tables itself).")
        return
    with open("unigreen_mysql.sql", encoding="utf-8") as f:
        sql = f.read()
    count = 0
    # A raw cursor sends each statement exactly as written, so text like
    # "10% off" isn't mistaken for a placeholder.
    conn = engine.raw_connection()
    try:
        cur = conn.cursor()
        for stmt in statements(sql):
            cur.execute(stmt)
            count += 1
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    print(f"seed.py: database created with sample data ({count} statements).")


if __name__ == "__main__":
    main()
