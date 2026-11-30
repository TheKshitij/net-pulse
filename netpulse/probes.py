"""Network probes. Each one targets a different layer so faults can be isolated."""
import platform, re, socket, statistics, subprocess, time, urllib.request
import dns.resolver

OS = platform.system()


def gateway():
    """Best-effort default gateway (your router) for Linux, macOS and Windows."""
    try:
        if OS == "Windows":
            out = subprocess.run(["route", "print", "0.0.0.0"], capture_output=True, text=True).stdout
            m = re.search(r"0\.0\.0\.0\s+0\.0\.0\.0\s+(\d+\.\d+\.\d+\.\d+)", out)
        elif OS == "Darwin":
            out = subprocess.run(["route", "-n", "get", "default"], capture_output=True, text=True).stdout
            m = re.search(r"gateway:\s*(\S+)", out)
        else:
            out = subprocess.run(["ip", "route", "show", "default"], capture_output=True, text=True).stdout
            m = re.search(r"default via (\S+)", out)
        return m.group(1) if m else None
    except Exception:
        return None


def ping(host, count=5):
    """ICMP echo (Layer 3). Returns mean RTT (ms), jitter (ms) and packet loss (%)."""
    if OS == "Windows":
        cmd = ["ping", "-n", str(count), "-w", "1000", host]
    elif OS == "Darwin":
        cmd = ["ping", "-c", str(count), "-W", "1000", host]  # macOS timeout is in ms
    else:
        cmd = ["ping", "-c", str(count), "-W", "1", host]
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=count * 2 + 5).stdout
    except Exception:
        return None
    times = [float(t) for t in re.findall(r"time[=<]\s*([\d.]+)\s*ms", out)]
    return {
        "rtt": statistics.mean(times) if times else None,
        "jitter": statistics.pstdev(times) if len(times) > 1 else 0.0,
        "loss": 100.0 * (count - len(times)) / count,
    }


def dns_time(name, server=None):
    """Time one DNS lookup (ms). server=None uses the system resolver. None = failed."""
    r = dns.resolver.Resolver(configure=server is None)
    if server:
        r.nameservers = [server]
    r.lifetime = 3
    start = time.perf_counter()
    try:
        r.resolve(name, "A")
    except Exception:
        return None
    return (time.perf_counter() - start) * 1000


def tcp_time(host, port=443):
    """TCP three-way handshake time (Layer 4) in ms. None = failed."""
    start = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=3):
            pass
    except Exception:
        return None
    return (time.perf_counter() - start) * 1000


def throughput(url="https://speed.cloudflare.com/__down?bytes=5000000"):
    """Download speed in Mbps over HTTPS. None = failed."""
    start, size = time.perf_counter(), 0
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "netpulse"}), timeout=15) as r:
            while chunk := r.read(65536):
                size += len(chunk)
    except Exception:
        return None
    return size * 8 / 1e6 / (time.perf_counter() - start)
