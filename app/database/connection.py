import psycopg2
import psycopg2.extras
import psycopg2.pool
from contextlib import contextmanager
from typing import List, Dict, Any, Optional
import logging
import threading

from app.config import get_settings

logger = logging.getLogger(__name__)

_pool: Optional[psycopg2.pool.ThreadedConnectionPool] = None
_pool_lock = threading.Lock()


def _get_pool() -> psycopg2.pool.ThreadedConnectionPool:
    global _pool
    if _pool is None:
        with _pool_lock:
            if _pool is None:
                settings = get_settings()
                _pool = psycopg2.pool.ThreadedConnectionPool(
                    minconn=1,
                    maxconn=10,
                    host=settings.lakebase_host,
                    port=settings.lakebase_port,
                    dbname=settings.lakebase_db,
                    user=settings.lakebase_user,
                    password=settings.lakebase_password,
                    sslmode="require",
                    connect_timeout=10,
                )
                logger.info("Lakebase connection pool initialised")
    return _pool


@contextmanager
def get_connection():
    # Lakebase recycles idle connections; validate before handing out and
    # discard dead ones so the pool replaces them on the next get.
    pool = _get_pool()
    conn = pool.getconn()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
    except psycopg2.Error:
        pool.putconn(conn, close=True)
        conn = pool.getconn()
    try:
        yield conn
    except psycopg2.Error:
        pool.putconn(conn, close=True)
        raise
    else:
        pool.putconn(conn)


def execute_query(query: str, params: Optional[tuple] = None) -> None:
    with get_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(query, params)
            conn.commit()
        finally:
            cursor.close()


def fetch_all(query: str, params: Optional[tuple] = None) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        try:
            cursor.execute(query, params)
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            cursor.close()


def fetch_one(query: str, params: Optional[tuple] = None) -> Optional[Dict[str, Any]]:
    with get_connection() as conn:
        cursor = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        try:
            cursor.execute(query, params)
            row = cursor.fetchone()
            return dict(row) if row else None
        finally:
            cursor.close()


def test_connection() -> bool:
    try:
        result = fetch_one("SELECT 1 as test")
        return result is not None and result.get("test") == 1
    except Exception as e:
        logger.error(f"Connection test failed: {e}")
        return False
