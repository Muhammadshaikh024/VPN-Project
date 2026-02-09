# Preserve route to VPN server (CRITICAL!)
# Route packets to the VPN server IP through the original network interface
# This ensures the VPN tunnel itself can communicate with the server
sudo ip route add 13.60.49.148 via 192.168.100.1 dev wlp2s0

# Remove the default route that sends all traffic through original interface
# This prevents routing conflicts with VPN
sudo ip route del default

# Add split routing for VPN (Standard VPN technique)
# Route first half of IP space (0.0.0.0 to 127.255.255.255) through VPN
sudo ip route add 0.0.0.0/1 dev tun1

# Route second half of IP space (128.0.0.0 to 255.255.255.255) through VPN
sudo ip route add 128.0.0.0/1 dev tun1