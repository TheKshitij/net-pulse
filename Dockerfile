# Runs the dashboard + API. Run the probe agent on the host machine (a container sees Docker's
# virtual network, not your real Wi-Fi) and point NETPULSE_DB at the same file via a volume.
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends iputils-ping iproute2 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV NETPULSE_DB=/data/netpulse.db
EXPOSE 8000
CMD ["uvicorn", "netpulse.server:app", "--host", "0.0.0.0", "--port", "8000"]
