"""Postgres (Supabase) data layer, a drop-in replacement for the old SQLite `get_db()`.

The rest of the app calls `db.execute(sql, params).fetchone()/.fetchall()` and
`db.commit()/.close()` exactly as it did with `sqlite3`. To keep that call shape
unchanged we translate the two dialect differences in one place here:

  * placeholders: the app writes sqlite-style `?`; psycopg uses `%s`. We rewrite
    `?` -> `%s` on execute (no literal `?` appears in any query, so this is safe).
  * new-row id: sqlite gave `cursor.lastrowid`; psycopg needs `RETURNING id`, so the
    few inserts that read a new id do `INSERT ... RETURNING id` + `fetchone()["id"]`
    at the call site.

`autocommit=True` so the many read-only request paths that `close()` without an
explicit `commit()` don't leave an open transaction; the app's explicit `commit()`
calls become harmless no-ops.
"""

import os

import psycopg
from psycopg.rows import dict_row

DATABASE_URL = os.environ.get("DATABASE_URL")


class _Conn:
    """Thin wrapper around a psycopg connection that accepts `?` placeholders."""

    def __init__(self, conn):
        self._conn = conn

    def execute(self, sql, params=None):
        if params and "?" in sql:
            sql = sql.replace("?", "%s")
        return self._conn.execute(sql, params)

    def commit(self):
        return self._conn.commit()

    def close(self):
        return self._conn.close()


def get_db():
    if not DATABASE_URL:
        raise RuntimeError(
            "DATABASE_URL is not set. Point it at your Supabase connection string."
        )
    conn = psycopg.connect(DATABASE_URL, row_factory=dict_row, autocommit=True)
    return _Conn(conn)
