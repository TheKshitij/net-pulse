# NetPulse: find out *why* your Wi-Fi is slow

Speed tests give one number. NetPulse probes the network layer by layer, stores the history, and tells you where the fault is: your Wi-Fi/router, the ISP, DNS, or raw bandwidth.

> Example verdict: *"DNS is slow, not your bandwidth. System resolver takes 740 ms vs 22 ms on 1.1.1.1. Switch to 1.1.1.1."*

## How it works

| Probe | Layer | What it tells you |
|---|---|---|
| ICMP ping to your **gateway** | Link / Network | Is the Wi-Fi or router the problem? |
| ICMP ping to **8.8.8.8** | Network | Is the ISP or upstream the problem? |
| DNS lookup, system resolver vs 1.1.1.1 | Application | Is your resolver slow or failing? |
| TCP handshake to google.com:443 | Transport | Are connections slow to open? |
| HTTPS download from Cloudflare | Application | Real throughput (every 10th cycle) |

`diagnose.py` compares medians over the last 15 minutes against thresholds, working from the router outward, so a healthy gateway rules out the local network before blaming the ISP. A rolling z-score flags latency spikes.

## Run it

```bash
pip install -r requirements.txt

# terminal 1: probe agent (run on the machine whose Wi-Fi you want to measure)
python -m netpulse.agent --location room-214 --interval 60

# terminal 2: dashboard
uvicorn netpulse.server:app --port 8000
# open http://localhost:8000
```

Run the agent from different spots (`--location library`, `--location mess`) and the dashboard lets you compare them.

**Try it with demo data first** (fake, for a quick look only):
```bash
python seed_demo.py
NETPULSE_DB=demo.db uvicorn netpulse.server:app --port 8000
```

## Docker (dashboard only)
```bash
docker build -t netpulse . && docker run -p 8000:8000 -v $(pwd)/data:/data netpulse
```
Run the agent on the host with `NETPULSE_DB=data/netpulse.db` so it measures your real network, not Docker's virtual one.

## Layout
```
netpulse/probes.py    ping, DNS, TCP, throughput, gateway detection
netpulse/diagnose.py  layer-by-layer rules + anomaly detection
netpulse/storage.py   SQLite
netpulse/agent.py     probe loop
netpulse/server.py    FastAPI endpoints
static/index.html     dashboard (Chart.js)
```

## Limitations
- Uses the system `ping`, so no admin rights are needed, but ICMP can be blocked on some networks.
- Gateway auto-detection is best-effort; pass `--gateway 192.168.1.1` if it fails.
- Thresholds in `diagnose.py` are sensible defaults, not universal. Tune them.

## Ideas to extend
Traceroute hop analysis, email/Telegram alerts, a Raspberry Pi deployment, per-device bandwidth via SNMP.
