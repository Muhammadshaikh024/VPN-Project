import socket
import os
import fcntl
import struct
import select
import time
from utils import encrypt, decrypt

# ============================================
# Configuration
# ============================================
TUN_DEVICE = "/dev/net/tun"
IFF_TUN    = 0x0001
IFF_NO_PI  = 0x1000
SERVER_IP   = "13.60.49.148"
SERVER_PORT = 9000
KEEPALIVE_INTERVAL = 30  # Send keep-alive every 30 seconds

# ============================================
# 1. Create TUN interface
# ============================================
def create_tun_interface():
    tun = os.open(TUN_DEVICE, os.O_RDWR)
    ifr = struct.pack("16sH", b"tun1", IFF_TUN | IFF_NO_PI)
    fcntl.ioctl(tun, 0x400454ca, ifr)  # TUNSETIFF
    print("[+] Created TUN interface: tun1")
    return tun

# ============================================
# 2. Connect to Server with Retry
# ============================================
def connect_to_server():
    while True:
        try:
            server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            server_socket.settimeout(10)  # Connection timeout
            server_socket.connect((SERVER_IP, SERVER_PORT))
            server_socket.settimeout(None)  # Reset to blocking
            print(f"[+] Connected to Tunnel Server {SERVER_IP}:{SERVER_PORT}")
            return server_socket
        except Exception as e:
            print(f"[!] Connection failed: {e}")
            print("[*] Retrying in 5 seconds...")
            time.sleep(5)

# ============================================
# 3. Send Keep-Alive Packet
# ============================================
def send_keepalive(sock):
    try:
        keepalive_data = b"VPN_KEEPALIVE"
        encrypted = encrypt(keepalive_data)
        sock.sendall(encrypted)
        print(f"[+] Sent keep-alive packet at {time.strftime('%H:%M:%S')}")
        return True
    except Exception as e:
        print(f"[!] Failed to send keep-alive: {e}")
        return False

# ============================================
# Main VPN Client
# ============================================
def main():
    tun = create_tun_interface()
    last_keepalive = time.time()
    
    while True:
        try:
            # Connect to server
            server_socket = connect_to_server()
            sockets = [tun, server_socket]
            
            print("[+] VPN Client started. Forwarding packets...")
            
            # Main forwarding loop
            while True:
                # Calculate timeout for keep-alive
                current_time = time.time()
                time_since_keepalive = current_time - last_keepalive
                timeout = max(0, KEEPALIVE_INTERVAL - time_since_keepalive)
                
                readable, _, _ = select.select(sockets, [], [], timeout)
                
                # Send keep-alive if timeout reached
                if not readable:
                    if send_keepalive(server_socket):
                        last_keepalive = time.time()
                    continue
                
                for s in readable:
                    # Data from SERVER → decrypt → write to TUN
                    if s is server_socket:
                        try:
                            encrypted_data = server_socket.recv(4096)
                            if not encrypted_data:
                                raise ConnectionError("Server closed connection")
                            
                            # Check if it's a keep-alive response (optional)
                            if encrypted_data == encrypt(b"VPN_KEEPALIVE"):
                                print(f"[+] Received keep-alive response at {time.strftime('%H:%M:%S')}")
                                continue
                            
                            decrypted_packet = decrypt(encrypted_data)
                            bytes_written = os.write(tun, decrypted_packet)
                            print(f"[Server → TUN] {bytes_written} bytes")
                            
                        except ConnectionError as e:
                            print(f"[!] {e}")
                            raise  # Break inner loop to reconnect
                        except Exception as e:
                            print(f"[!] Error receiving from server: {e}")
                            raise
                    
                    # Data from TUN → encrypt → send to SERVER
                    elif s == tun:
                        try:
                            packet = os.read(tun, 4096)
                            if packet:
                                encrypted_packet = encrypt(packet)
                                server_socket.sendall(encrypted_packet)
                                print(f"[TUN → Server] {len(packet)} bytes")
                        except Exception as e:
                            print(f"[!] Error sending to server: {e}")
                            raise
                
        except (ConnectionError, socket.error, OSError) as e:
            print(f"[!] VPN connection lost: {e}")
            print("[*] Attempting to reconnect in 3 seconds...")
            
            # Clean up server socket
            try:
                server_socket.close()
            except:
                pass
            
            time.sleep(3)
            
        except KeyboardInterrupt:
            print("\n[!] VPN client shutting down...")
            break
        
        except Exception as e:
            print(f"[!] Unexpected error: {e}")
            print("[*] Restarting in 5 seconds...")
            time.sleep(5)

    # Cleanup
    try:
        server_socket.close()
    except:
        pass
    os.close(tun)
    print("[+] VPN client terminated.")

# ============================================
# Run the VPN client
# ============================================
if __name__ == "__main__":
    main()