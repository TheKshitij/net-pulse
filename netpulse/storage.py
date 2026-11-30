import os, sqlite3, time

DB = os.environ.get("NETPULSE_DB", "netpulse.db")


def conn():
    c = sqlite3.connect(DB, timeout=10)
    c.row_factory = sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS samples(ts REAL, location TEXT, metric TEXT, target TEXT, value REAL)")
    c.execute("CREATE INDEX IF NOT EXISTS ix_metric_ts ON samples(metric, ts)")
    return c


def save(rows, location):
    ts = time.time()
    with conn() as c:
        c.executemany("INSERT INTO samples VALUES (?,?,?,?,?)", [(ts, location, m, t, v) for m, t, v in rows])


def _where(since, location, metric=None):
    sql, args = "ts > ?", [since]
    if metric:
        sql, args = sql + " AND metric = ?", args + [metric]
    if location:
        sql, args = sql + " AND location = ?", args + [location]
    return sql, args


def query(metric, since, location=None):
    sql, args = _where(since, location, metric)
    with conn() as c:
        return [dict(r) for r in c.execute(f"SELECT ts, target, value FROM samples WHERE {sql} ORDER BY ts", args)]


def recent(since, location=None):
    sql, args = _where(since, location)
    with conn() as c:
        return [dict(r) for r in c.execute(f"SELECT * FROM samples WHERE {sql}", args)]


def hourly(metric, since, location=None):
    """Average by hour of day, so evening/peak-hour patterns show up."""
    sql, args = _where(since, location, metric)
    q = ("SELECT strftime('%H', ts, 'unixepoch', 'localtime') AS h, target, AVG(value) AS v "
         f"FROM samples WHERE {sql} GROUP BY h, target")
    with conn() as c:
        return [dict(r) for r in c.execute(q, args)]


def locations():
    with conn() as c:
        return [r[0] for r in c.execute("SELECT DISTINCT location FROM samples ORDER BY 1")]
