#!/bin/bash

echo "[+] Setting up CLIENT tun1 interface..."

# Delete old tun1 if exists
sudo ip link del tun1 2>/dev/null

# Create tun1
sudo ip tuntap add dev tun1 mode tun

# Assign IP
sudo ip addr add 10.8.0.2/24 dev tun1

# Bring interface up
sudo ip link set tun1 up

# DO NOT ADD ROUTES HERE - let client_route.sh handle it AFTER connection
# Just add route to VPN server itself through regular interface
VPN_SERVER="13.60.49.148"
DEFAULT_GW=$(ip route | grep default | awk '{print $3}')
REAL_IFACE=$(ip route | grep default | awk '{print $5}')

sudo ip route add $VPN_SERVER via $DEFAULT_GW dev $REAL_IFACE

echo "[+] CLIENT tun1 configured with IP 10.8.0.2"
echo "[+] Route to VPN server preserved via $REAL_IFACE"
echo "[+] You can now run:  sudo python3 client.py"