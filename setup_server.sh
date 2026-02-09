#!/bin/bash

echo "[+] Setting up SERVER tun0 interface..."

# Delete old tun0 if exists
sudo ip link del tun0 2>/dev/null

# Create tun0 (Python will recreate it, but this avoids conflicts)
sudo ip tuntap add dev tun0 mode tun

# Assign IP
sudo ip addr add 10.8.0.1/24 dev tun0

# Bring interface up
sudo ip link set tun0 up

echo "[+] SERVER tun0 configured with IP 10.0.0.1"
echo "[+] You can now run:  sudo python3 server.py"
