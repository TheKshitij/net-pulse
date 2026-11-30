"""Rule-based diagnosis: walk up the network layers and report the first one that is broken."""
from statistics import mean, median, pstdev


def _vals(rows, metric, target):
    return [r["value"] for r in rows if r["metric"] == metric and r["target"] == target and r["value"] is not None]


def _med(rows, metric, target):
    v = _vals(rows, metric, target)
    return median(v) if v else None


def _fail_rate(rows, metric, target):
    xs = [r["value"] for r in rows if r["metric"] == metric and r["target"] == target]
    return 100 * sum(v is None for v in xs) / len(xs) if xs else 0


def _f(x, unit="ms"):
    return "n/a" if x is None else f"{x:.0f} {unit}"


def diagnose(rows):
    g_loss, g_rtt = _med(rows, "ping_loss", "gateway"), _med(rows, "ping_rtt", "gateway")
    i_loss, i_rtt = _med(rows, "ping_loss", "internet"), _med(rows, "ping_rtt", "internet")
    d_sys, d_pub = _med(rows, "dns_ms", "system"), _med(rows, "dns_ms", "1.1.1.1")
    d_fail = _fail_rate(rows, "dns_ms", "system")
    tcp, bw = _med(rows, "tcp_ms", "google.com"), _med(rows, "throughput_mbps", "cloudflare")

    if not rows:
        return [dict(severity="info", layer="-", title="Waiting for data",
                     msg="No samples in this window yet.", fix="Start the agent: python -m netpulse.agent")]
    out = []

    def add(sev, layer, title, msg, fix):
        out.append(dict(severity=sev, layer=layer, title=title, msg=msg, fix=fix))

    if (g_loss or 0) > 5 or (g_rtt or 0) > 50:
        add("critical", "Link / Wi-Fi", "The problem is your Wi-Fi or router",
            f"Gateway latency {_f(g_rtt)}, packet loss {_f(g_loss, '%')}. Delay starts before traffic leaves your network.",
            "Move closer to the access point, prefer 5 GHz, or reduce devices on the same AP.")
    elif (i_loss or 0) > 5 or (i_rtt or 0) > 150:
        add("critical", "Network / ISP", "The problem is past your router",
            f"Gateway is healthy ({_f(g_rtt)}) but the internet is slow: latency {_f(i_rtt)}, loss {_f(i_loss, '%')}.",
            "Likely the ISP or upstream congestion. Log the times and raise a complaint with them.")
    if d_fail > 50 or (d_sys or 0) > 200 and (d_pub is None or d_sys > 3 * d_pub):
        add("critical" if d_fail > 50 else "warning", "DNS", "DNS is slow, not your bandwidth",
            f"System resolver takes {_f(d_sys)} (failure rate {d_fail:.0f}%) vs {_f(d_pub)} on 1.1.1.1.",
            "Switch the device or router DNS to 1.1.1.1 or 8.8.8.8.")
    if tcp is not None and tcp > 400 and (i_rtt or 0) < 100:
        add("warning", "Transport", "Connections are slow to open",
            f"TCP handshake takes {_f(tcp)} although ping is only {_f(i_rtt)}.",
            "Path or server-side issue (firewall, proxy, overloaded route).")
    if bw is not None and bw < 5:
        add("warning", "Throughput", "Bandwidth is low", f"Download speed is {_f(bw, 'Mbps')}.",
            "Check how many devices are downloading, or ask the ISP about your plan.")
    return out or [dict(severity="ok", layer="-", title="Network looks healthy",
                        msg=f"Gateway {_f(g_rtt)}, internet {_f(i_rtt)}, DNS {_f(d_sys)}.", fix="")]


def anomalies(points, window=30, z=3.0):
    """Timestamps where a value is more than z standard deviations above the rolling mean."""
    pts = [(t, v) for t, v in points if v is not None]
    hits = []
    for i in range(10, len(pts)):
        w = [v for _, v in pts[max(0, i - window):i]]
        sd = pstdev(w)
        if sd and (pts[i][1] - mean(w)) / sd > z:
            hits.append(pts[i][0])
    return hits
