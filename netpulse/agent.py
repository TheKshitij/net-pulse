"""Probe agent. Run: python -m netpulse.agent --location room-214 --interval 60"""
import argparse, time
from . import probes, storage


def cycle(gw, n):
    rows = []
    targets = {"gateway": gw, "internet": "8.8.8.8"} if gw else {"internet": "8.8.8.8"}
    for label, host in targets.items():
        p = probes.ping(host)
        if p:
            rows += [("ping_rtt", label, p["rtt"]), ("ping_loss", label, p["loss"]), ("ping_jitter", label, p["jitter"])]
    rows += [("dns_ms", "system", probes.dns_time("google.com")),
             ("dns_ms", "1.1.1.1", probes.dns_time("google.com", "1.1.1.1")),
             ("tcp_ms", "google.com", probes.tcp_time("google.com"))]
    if n % 10 == 0:  # throughput is heavier, so run it less often
        rows.append(("throughput_mbps", "cloudflare", probes.throughput()))
    return rows


def main():
    ap = argparse.ArgumentParser(description="NetPulse probe agent")
    ap.add_argument("--location", default="default", help="label such as room-214 or library")
    ap.add_argument("--interval", type=int, default=60, help="seconds between probe cycles")
    ap.add_argument("--gateway", default=None, help="router IP (auto-detected if omitted)")
    a = ap.parse_args()
    gw = a.gateway or probes.gateway()
    print(f"NetPulse agent | location={a.location} gateway={gw or 'not found'} interval={a.interval}s")
    n = 0
    while True:
        start = time.time()
        try:
            rows = cycle(gw, n)
            storage.save(rows, a.location)
            print(time.strftime("%H:%M:%S"), {f"{m}:{t}": None if v is None else round(v, 1) for m, t, v in rows})
        except Exception as e:
            print("cycle failed:", e)
        n += 1
        time.sleep(max(1, a.interval - (time.time() - start)))


if __name__ == "__main__":
    main()
