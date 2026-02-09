sudo sysctl -w net.ipv4.ip_forward=1
#!/bin/bash

# Your real network interface
WAN="wlp2s0"

# Bring tun0 up with server-side IP
# sudo ip addr add 10.8.0.1/24 dev tun0
# sudo ip link set tun0 up

# Enable IP forwarding
sudo sysctl -w net.ipv4.ip_forward=1

sudo iptables -t nat -F
sudo iptables -F

# NAT for outgoing packets
sudo iptables -t nat -A POSTROUTING -o $WAN -j MASQUERADE

# Allow forwarding tun0 <-> WAN
sudo iptables -A FORWARD -i tun0 -o $WAN -j ACCEPT
sudo iptables -A FORWARD -i $WAN -o tun0 -m state --state RELATED,ESTABLISHED -j ACCEPT

echo "[+] Server routing configured for tun0"
