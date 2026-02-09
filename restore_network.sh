#!/bin/bash

# -------------------------
# Real network interface
# -------------------------
REAL_IFACE="wlp2s0"

# -------------------------
# VPN TUN interfaces
# -------------------------
TUN0="tun0"
TUN1="tun1"

echo "[+] Restoring network..."

# 1. Delete VPN routes
sudo ip route del 0.0.0.0/1 dev $TUN1 2>/dev/null
sudo ip route del 128.0.0.0/1 dev $TUN1 2>/dev/null
sudo ip route del 10.8.0.0/24 dev $TUN1 2>/dev/null

sudo ip route del 10.8.0.0/24 dev $TUN0 2>/dev/null

# 2. Bring down TUN interfaces and flush IPs
sudo ip link set $TUN0 down 2>/dev/null
sudo ip link set $TUN1 down 2>/dev/null

sudo ip addr flush dev $TUN0 2>/dev/null
sudo ip addr flush dev $TUN1 2>/dev/null

# 3. Restore default route through real interface
GATEWAY=$(ip route | grep "$REAL_IFACE" | awk '/default/ {print $3}')
if [ -z "$GATEWAY" ]; then
    # If no gateway found, set default to common LAN gateway
    # Change this if your gateway is different
    GATEWAY="192.168.1.1"
fi
sudo ip route add default via $GATEWAY dev $REAL_IFACE

echo "[+] Network restored. Default route: $REAL_IFACE via $GATEWAY"
