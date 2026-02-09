import socket
import select
from utils import encrypt, decrypt
import os
import fcntl
import struct
import time

# TUN constants
TUN_DEVICE = "/dev/net/tun"
IFF_TUN = 0x0001
IFF_NO_PI = 0x1000
LISTEN_PORT = 9000
KEEPALIVE_TIMEOUT = 45  # Disconnect if no data for 45 seconds

print("[+] Starting VPN Server...")

# Create listening socket
server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server_socket.bind(("0.0.0.0", LISTEN_PORT))
server_socket.listen(1)
print(f"[+] Server listening on port {LISTEN_PORT}")

def handle_client(client_socket, client_address):
    """Handle a single VPN client connection"""
    print(f"[+] Handling client {client_address}")
    
    # Create TUN interface
    tun = os.open(TUN_DEVICE, os.O_RDWR)
    ifr = struct.pack('16sH', b'tun0', IFF_TUN | IFF_NO_PI)
    fcntl.ioctl(tun, 0x400454ca, ifr)
    print("[+] TUN interface tun0 created")
    
    sockets = [client_socket, tun]
    last_activity = time.time()
    
    try:
        while True:
            # Calculate timeout for keep-alive check
            idle_time = time.time() - last_activity
            timeout = max(1, KEEPALIVE_TIMEOUT - idle_time) if idle_time < KEEPALIVE_TIMEOUT else 1
            
            readable, _, _ = select.select(sockets, [], [], timeout)
            
            # Check for timeout (client inactive)
            if not readable:
                if time.time() - last_activity > KEEPALIVE_TIMEOUT:
                    print(f"[!] Client {client_address} timeout - no activity for {KEEPALIVE_TIMEOUT} seconds")
                    break
                continue
            
            for s in readable:
                if s is client_socket:
                    # Data from client
                    try:
                        encrypted_data = client_socket.recv(4096)
                        if not encrypted_data:
                            print(f"[!] Client {client_address} disconnected")
                            return False
                        
                        last_activity = time.time()
                        
                        # Check if it's a keep-alive packet
                        try:
                            decrypted_data = decrypt(encrypted_data)
                            if decrypted_data == b"VPN_KEEPALIVE":
                                # Send keep-alive response
                                response = encrypt(b"VPN_KEEPALIVE_RESPONSE")
                                client_socket.sendall(response)
                                print(f"[+] Keep-alive from {client_address}")
                                continue
                        except:
                            pass  # Not a keep-alive, process normally
                        
                        # Normal packet processing
                        decrypted_data = decrypt(encrypted_data)
                        bytes_written = os.write(tun, decrypted_data)
                        print(f"[{client_address} → TUN] {len(decrypted_data)} bytes")
                        
                    except (ConnectionResetError, BrokenPipeError, socket.error) as e:
                        print(f"[!] Client connection error: {e}")
                        return False
                    except Exception as e:
                        print(f"[!] Error processing client data: {e}")
                        continue
                
                elif s is tun:
                    # Data from TUN
                    try:
                        packet = os.read(tun, 4096)
                        if packet:
                            encrypted_packet = encrypt(packet)
                            client_socket.sendall(encrypted_packet)
                            last_activity = time.time()
                            print(f"[TUN → {client_address}] {len(packet)} bytes")
                    except Exception as e:
                        print(f"[!] Error sending to client: {e}")
                        continue
            
            # Small sleep to prevent CPU overload
            time.sleep(0.001)
            
    except KeyboardInterrupt:
        print("[!] Server shutdown requested")
        return True
    except Exception as e:
        print(f"[!] Unexpected error in client handler: {e}")
        return False
    finally:
        # Cleanup
        try:
            client_socket.close()
        except:
            pass
        os.close(tun)
        print(f"[+] Client {client_address} session ended")
    
    return False

def main():
    """Main server loop that accepts and handles clients"""
    print("[+] VPN Server ready. Waiting for connections...")
    
    while True:
        try:
            # Accept new client
            client_socket, client_address = server_socket.accept()
            print(f"[+] New connection from {client_address}")
            
            # Set socket timeout
            client_socket.settimeout(KEEPALIVE_TIMEOUT + 10)
            
            # Handle this client
            should_exit = handle_client(client_socket, client_address)
            
            if should_exit:
                break
                
            print("[+] Ready for next client connection...")
            
        except KeyboardInterrupt:
            print("\n[!] Server shutting down...")
            break
        except Exception as e:
            print(f"[!] Error accepting connection: {e}")
            time.sleep(2)  # Wait before retrying
    
    # Final cleanup
    server_socket.close()
    print("[+] Server terminated.")

if __name__ == "__main__":
    main()