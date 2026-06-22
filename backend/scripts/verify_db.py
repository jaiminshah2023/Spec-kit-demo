"""Quick DB inspector used to verify Alembic migration output."""

import sqlite3
import sys

db = sys.argv[1] if len(sys.argv) > 1 else "app.db"
c = sqlite3.connect(db)
cur = c.cursor()
tables = [r[0] for r in cur.execute(
    "select name from sqlite_master where type='table' order by name"
)]


def count(t):
    try:
        return cur.execute(f"select count(*) from {t}").fetchone()[0]
    except sqlite3.OperationalError:
        return "MISSING"


av = cur.execute("select version_num from alembic_version").fetchone()
has_origin = any(r[1] == "origin_company" for r in cur.execute("PRAGMA table_info(ideas)"))
print("alembic_version:", av[0] if av else None)
print("tags:", count("tags"))
print("experts:", count("experts"))
print("expert_expertise:", count("expert_expertise"))
print("idea_votes:", count("idea_votes"))
print("ideas.origin_company present:", has_origin)
c.close()
