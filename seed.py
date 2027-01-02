"""Sets up the database the first time the website starts on a server.

If the tables don't exist yet, it runs unigreen_mysql.sql (tables + sample data),
skipping the CREATE DATABASE / USE lines because the host already gives us a
database. If the tables are already there, it does nothing, so your real data
is never wiped.

    python seed.py
"""
import os
import re

os.chdir(os.path.dirname(os.path.abspath(__file__)))   # run from the project folder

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
    with open("unigreen_mysql.sql", encoding="utf-8") as f:
        sql = f.read()

    if engine.dialect.name != "mysql":
        seed_sqlite(sql)
        return
    if inspect(engine).has_table("users"):
        print("seed.py: tables already exist, nothing to do.")
        return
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


def seed_sqlite(sql):
    """No MySQL (e.g. a free host): make the tables from models.py and load the
    same sample rows, only if the users table is still empty."""
    import models  # noqa: F401  (registers the tables)
    from database import Base

    Base.metadata.create_all(bind=engine)
    conn = engine.raw_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM users")
        if cur.fetchone()[0]:
            print("seed.py: SQLite already has data, nothing to do.")
            return
        count = 0
        for stmt in statements(sql):
            if stmt.upper().startswith("INSERT"):
                cur.execute(stmt)
                count += 1
        conn.commit()
        print(f"seed.py: SQLite database filled with sample data ({count} inserts).")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
