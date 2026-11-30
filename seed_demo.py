"""Generate DEMO data (3 days, evening DNS slowdown) so the dashboard has something to show.
Writes to demo.db. This is fake data: never present it as real results."""
import os, random, time
os.environ.setdefault("NETPULSE_DB", "demo.db")
from netpulse import storage

random.seed(7)
now, rows = time.time(), []
for i in range(3 * 24 * 12):  # one cycle every 5 minutes
    ts = now - i * 300
    h = time.localtime(ts).tm_hour
    slow = 20 <= h <= 23 or i < 6  # evening peak, and right now so the demo shows a diagnosis
    spike = random.random() < 0.01
    cyc = [("ping_rtt", "gateway", random.gauss(5, 1.5) + (80 if spike else 0)),
           ("ping_loss", "gateway", 0.0), ("ping_loss", "internet", 0.0 if random.random() > .05 else 20.0),
           ("ping_rtt", "internet", random.gauss(28, 4)),
           ("dns_ms", "system", random.uniform(500, 900) if slow else random.gauss(25, 6)),
           ("dns_ms", "1.1.1.1", random.gauss(22, 5)),
           ("tcp_ms", "google.com", random.gauss(45, 8))]
    if i % 10 == 0:
        cyc.append(("throughput_mbps", "cloudflare", random.gauss(22 if slow else 45, 4)))
    rows += [(ts, "demo", m, t, max(v, 0.5)) for m, t, v in cyc]
with storage.conn() as c:
    c.executemany("INSERT INTO samples VALUES (?,?,?,?,?)", rows)
print(f"Seeded {len(rows)} demo samples into {storage.DB}")
