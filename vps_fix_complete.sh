#!/bin/bash
echo "[+] Fixing VPS routing completely..."

# Enable IP forwarding
sudo sysctl -w net.ipv4.ip_forward=1

# Flush everything
sudo iptables -F
sudo iptables -t nat -F
sudo iptables -t mangle -F
sudo iptables -X

# Default policies
sudo iptables -P INPUT ACCEPT
sudo iptables -P FORWARD ACCEPT
sudo iptables -P OUTPUT ACCEPT

# MASQUERADE (NAT) for VPN clients
sudo iptables -t nat -A POSTROUTING -s 10.8.0.0/24 -o ens5 -j MAS>

# SPECIFIC forward rules (CRITICAL!)
sudo iptables -A FORWARD -i tun0 -o ens5 -j ACCEPT
sudo iptables -A FORWARD -i ens5 -o tun0 -m state --state RELATED>

# Fix TCP MSS
sudo iptables -t mangle -A FORWARD -p tcp --tcp-flags SYN,RST SYN>

echo "[+] VPS routing fixed. Checking..."
