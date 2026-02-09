key = b'mysecretkey'

def encrypt(data):
    try:
        # Add a simple header to identify packet type
        header = b'DATA' if data != b'VPN_KEEPALIVE' else b'KEEP'
        encrypted = bytes([b ^ key[i % len(key)] for i, b in enumerate(data)])
        return header + encrypted
    except:
        return b'KEEP' + data  # Fallback for keep-alive

def decrypt(data):
    if len(data) < 4:
        return data
    
    header = data[:4]
    encrypted = data[4:]
    
    try:
        decrypted = bytes([b ^ key[i % len(key)] for i, b in enumerate(encrypted)])
        
        # If it was a keep-alive, return special marker
        if header == b'KEEP' and decrypted == b'VPN_KEEPALIVE':
            return b'VPN_KEEPALIVE'
        
        return decrypted
    except:
        return data[4:]  # Fallback