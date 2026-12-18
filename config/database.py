"""
Dual-Engine Database Adapter for Render Free Plan Deployment & Local Execution.

Supports:
  1. Render Managed PostgreSQL (via DATABASE_URL environment variable, using psycopg3).
  2. Local High-Performance SQLite (student_analytics.db with WAL & memory PRAGMAs).

All Railway and MySQL dependencies have been completely removed.
"""
import os
import re
import queue
import sqlite3
import threading
from dotenv import load_dotenv

load_dotenv(override=True)

SECRET_KEY = os.getenv('SECRET_KEY', 'msec_it_student_analytics_secret_key_2026')
DB_POOL_SIZE = int(os.getenv('DB_POOL_SIZE', 5))
SQLITE_DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'student_analytics.db'
)

# Tables whose auto-generated primary key is named 'id'
_SERIAL_ID_TABLES = {
    'users', 'attendance', 'internal_marks', 'timetable',
    'notifications', 'notification_dismissals', 'notes',
    'gallery', 'mark_correction_requests', 'audit_log', 'upload_log'
}
_INSERT_TABLE_RE = re.compile(r'^\s*INSERT\s+INTO\s+([a-zA-Z_][a-zA-Z0-9_]*)', re.IGNORECASE)


def _get_database_url():
    url = os.getenv('DATABASE_URL', '').strip()
    if url.startswith('postgres://'):
        url = 'postgresql://' + url[len('postgres://'):]
    return url


def get_active_engine():
    """Returns 'postgres' if DATABASE_URL is configured and DB_TYPE != 'sqlite', else 'sqlite'."""
    db_type = os.getenv('DB_TYPE', '').strip().lower()
    if db_type == 'sqlite':
        return 'sqlite'
    if _get_database_url():
        return 'postgres'
    return 'sqlite'


def _create_sqlite_connection():
    """Creates a high-performance SQLite connection with optimal pragmas."""
    conn = sqlite3.connect(SQLITE_DB_PATH, check_same_thread=False, timeout=15.0)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.cursor()
        cur.execute("PRAGMA journal_mode = WAL")
        cur.execute("PRAGMA synchronous = NORMAL")
        cur.execute("PRAGMA cache_size = -64000")
        cur.execute("PRAGMA temp_store = MEMORY")
        cur.execute("PRAGMA mmap_size = 268435456")
        cur.execute("PRAGMA foreign_keys = ON")
        cur.close()
    except Exception:
        pass
    return conn


class PooledPostgresConnection:
    """Proxy wrapper around a psycopg connection that returns it to the pool on close()."""
    def __init__(self, raw_conn, pool):
        self._raw_conn = raw_conn
        self._pool = pool
        self._is_closed = False

    def close(self):
        if not self._is_closed:
            self._is_closed = True
            if self._pool and self._raw_conn:
                self._pool.return_connection(self._raw_conn)

    def cursor(self, *args, **kwargs):
        return self._raw_conn.cursor(*args, **kwargs)

    def commit(self):
        return self._raw_conn.commit()

    def rollback(self):
        return self._raw_conn.rollback()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def __getattr__(self, name):
        return getattr(self._raw_conn, name)


class PostgresConnectionPool:
    """Thread-safe connection pool for Render Managed PostgreSQL."""
    def __init__(self, pool_size=5):
        self.pool_size = max(2, pool_size)
        self.queue = queue.Queue(maxsize=self.pool_size)
        self.total_created = 0
        self.lock = threading.Lock()

    def _create_raw_connection(self):
        import psycopg
        from psycopg.rows import dict_row
        db_url = _get_database_url()
        if not db_url:
            raise RuntimeError("DATABASE_URL is not configured for PostgreSQL.")
        return psycopg.connect(
            db_url,
            row_factory=dict_row,
            connect_timeout=10,
            autocommit=False,
        )

    def _is_healthy(self, conn):
        try:
            if conn and not conn.closed:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1")
                conn.commit()
                return True
        except Exception:
            return False
        return False

    def _safe_close(self, conn):
        try:
            if conn:
                conn.close()
        except Exception:
            pass

    def get_connection(self, timeout=10.0):
        try:
            conn = self.queue.get_nowait()
            if self._is_healthy(conn):
                return conn
            self._safe_close(conn)
            with self.lock:
                self.total_created = max(0, self.total_created - 1)
        except queue.Empty:
            pass

        with self.lock:
            if self.total_created < self.pool_size:
                self.total_created += 1
                try:
                    return self._create_raw_connection()
                except Exception:
                    self.total_created = max(0, self.total_created - 1)
                    raise

        try:
            conn = self.queue.get(timeout=timeout)
            if self._is_healthy(conn):
                return conn
            self._safe_close(conn)
            return self._create_raw_connection()
        except queue.Empty:
            return self._create_raw_connection()

    def return_connection(self, conn):
        if not conn:
            return
        try:
            if not conn.closed:
                conn.rollback()
                self.queue.put_nowait(conn)
                return
        except Exception:
            pass
        self._safe_close(conn)
        with self.lock:
            self.total_created = max(0, self.total_created - 1)


_pg_pool = PostgresConnectionPool(pool_size=DB_POOL_SIZE)


def get_db_connection():
    """
    Returns (connection, engine_name) where engine_name is 'postgres' or 'sqlite'.
    """
    engine = get_active_engine()
    fallback_allowed = os.getenv('DB_FALLBACK', 'true').lower() in ('true', '1', 'yes')

    if engine == 'sqlite':
        return _create_sqlite_connection(), 'sqlite'

    try:
        raw_conn = _pg_pool.get_connection()
        return PooledPostgresConnection(raw_conn, _pg_pool), 'postgres'
    except Exception as err:
        print(f"Notice: PostgreSQL connection failed ({err}).")
        if fallback_allowed:
            return _create_sqlite_connection(), 'sqlite'
        raise err


def _execute_sqlite(query, params, fetchall, fetchone, commit):
    conn = _create_sqlite_connection()
    cursor = None
    try:
        sqlite_query = query.replace('%s', '?')
        cursor = conn.cursor()
        cursor.execute(sqlite_query, params)
        if commit:
            conn.commit()
            return cursor.lastrowid
        if fetchone:
            row = cursor.fetchone()
            return dict(row) if row else None
        if fetchall:
            rows = cursor.fetchall()
            return [dict(r) for r in rows]
        return None
    finally:
        if cursor:
            try:
                cursor.close()
            except Exception:
                pass
        if conn:
            try:
                conn.close()
            except Exception:
                pass


def _maybe_append_returning_id(query):
    """Appends RETURNING id for PostgreSQL INSERT statements on serial-id tables."""
    if 'returning' in query.lower():
        return query, False
    match = _INSERT_TABLE_RE.match(query)
    if not match:
        return query, False
    tbl = match.group(1).lower()
    if tbl in _SERIAL_ID_TABLES:
        stripped = query.rstrip().rstrip(';')
        return f"{stripped} RETURNING id", True
    return query, False


def execute_query(query, params=(), fetchall=True, fetchone=False, commit=False):
    """
    Executes a parameterized SQL query on PostgreSQL (Render) or SQLite (local/fallback).
    """
    engine = get_active_engine()
    fallback_allowed = os.getenv('DB_FALLBACK', 'true').lower() in ('true', '1', 'yes')

    if engine == 'sqlite':
        return _execute_sqlite(query, params, fetchall, fetchone, commit)

    raw_conn = None
    cursor = None
    try:
        raw_conn = _pg_pool.get_connection()
        cursor = raw_conn.cursor()

        if commit:
            pg_query, has_ret = _maybe_append_returning_id(query)
            cursor.execute(pg_query, params)
            inserted_id = None
            if has_ret:
                row = cursor.fetchone()
                inserted_id = row['id'] if row else None
            raw_conn.commit()
            return inserted_id

        cursor.execute(query, params)
        if fetchone:
            row = cursor.fetchone()
            raw_conn.commit()
            return dict(row) if row else None
        if fetchall:
            rows = cursor.fetchall()
            raw_conn.commit()
            return [dict(r) for r in rows]
        raw_conn.commit()
        return None
    except Exception as e:
        if raw_conn:
            try:
                raw_conn.rollback()
            except Exception:
                pass
        if fallback_allowed and os.path.exists(SQLITE_DB_PATH):
            print(f"Notice: PostgreSQL query failed ({e}), falling back to SQLite.")
            return _execute_sqlite(query, params, fetchall, fetchone, commit)
        raise e
    finally:
        if cursor:
            try:
                cursor.close()
            except Exception:
                pass
        if raw_conn:
            _pg_pool.return_connection(raw_conn)


def execute_many(query, seq_of_params):
    """Executes a batch of parameterized queries in a single transaction."""
    if not seq_of_params:
        return 0
    engine = get_active_engine()

    if engine == 'sqlite':
        conn = _create_sqlite_connection()
        cursor = None
        try:
            sqlite_query = query.replace('%s', '?')
            cursor = conn.cursor()
            cursor.executemany(sqlite_query, seq_of_params)
            conn.commit()
            return cursor.rowcount
        finally:
            if cursor:
                try:
                    cursor.close()
                except Exception:
                    pass
            if conn:
                try:
                    conn.close()
                except Exception:
                    pass

    raw_conn = None
    cursor = None
    try:
        raw_conn = _pg_pool.get_connection()
        cursor = raw_conn.cursor()
        cursor.executemany(query, seq_of_params)
        raw_conn.commit()
        return cursor.rowcount
    except Exception as e:
        if raw_conn:
            try:
                raw_conn.rollback()
            except Exception:
                pass
        raise e
    finally:
        if cursor:
            try:
                cursor.close()
            except Exception:
                pass
        if raw_conn:
            _pg_pool.return_connection(raw_conn)


def fetch_all(query, params=()):
    """Executes a query and returns all matching records as a list of dictionaries."""
    return execute_query(query, params, fetchall=True)


def fetch_one(query, params=()):
    """Executes a query and returns a single matching record as a dictionary or None."""
    return execute_query(query, params, fetchone=True)


def execute(query, params=()):
    """Executes an INSERT/UPDATE/DELETE query with commit and returns inserted id/lastrowid."""
    return execute_query(query, params, commit=True)
