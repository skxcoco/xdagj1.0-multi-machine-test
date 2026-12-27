#!/usr/bin/env python3
import socket, sys, time

def process(data):
    out = bytearray(); clean = bytearray(); i = 0
    while i < len(data):
        b = data[i]
        if b == 255 and i + 1 < len(data):
            cmd = data[i+1]
            if cmd == 255:
                clean.append(255); i += 2
            elif cmd in (251, 252):
                if i + 2 < len(data):
                    out += bytes([255, 253 if cmd == 251 else 254, data[i+2]])
                i += 3
            elif cmd in (253, 254):
                if i + 2 < len(data):
                    out += bytes([255, 251 if cmd == 253 else 252, data[i+2]])
                i += 3
            elif cmd == 250:
                j = data.find(bytes([255, 240]), i + 2)
                i = (j + 2) if j >= 0 else len(data)
            else:
                i += 2
        else:
            clean.append(b); i += 1
    return bytes(out), bytes(clean)

def run(port, password, command, timeout=30):
    s = socket.create_connection(("127.0.0.1", int(port)), 10)
    s.settimeout(0.5)
    buf = bytearray()
    def pump(until, seconds):
        end = time.time() + seconds
        while time.time() < end:
            try:
                chunk = s.recv(4096)
            except socket.timeout:
                chunk = None
            if chunk:
                resp, clean = process(chunk)
                if resp:
                    s.sendall(resp)
                buf.extend(clean)
            if until in buf:
                return True
        return until in buf
    pump(b"Enter Admin password>", 15)
    s.sendall(password.encode() + b"\r\n")
    pump(b"xdag>", 15)
    s.sendall(command.encode() + b"\r\n")
    pump(b"xdag>", timeout)
    try:
        s.sendall(b"quit\r\n")
    except Exception:
        pass
    time.sleep(0.5)
    try:
        while True:
            chunk = s.recv(4096)
            if not chunk:
                break
            resp, clean = process(chunk)
            if resp:
                s.sendall(resp)
            buf.extend(clean)
    except Exception:
        pass
    s.close()
    return buf.decode(errors="replace")

if __name__ == "__main__":
    print(run(sys.argv[1], sys.argv[2], " ".join(sys.argv[3:])))
