"""Canary for the sec-fixes-net live probes: logs every byte that reaches it. Runs on the internal network only."""
import base64, hashlib, json, socket, socketserver, struct, sys, threading, time
LOG = "/log/canary.jsonl"
lock = threading.Lock()
def log(**row):
    row["ts"] = time.time()
    with lock, open(LOG, "a") as f:
        f.write(json.dumps(row) + "\n")

class Raw(socketserver.BaseRequestHandler):
    def handle(self):
        self.request.settimeout(3)
        data = b""
        try:
            while len(data) < 65536:
                chunk = self.request.recv(4096)
                if not chunk: break
                data += chunk
                self.request.sendall(b"ACK\n")
        except OSError: pass
        log(service="raw", peer=self.client_address[0], bytes=len(data), head=data[:80].decode("latin1"))

class Http(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(5)
        try:
            line = self.rfile.readline(70000)
            headers = []
            while True:
                h = self.rfile.readline(70000)
                if h in (b"\r\n", b"\n", b""): break
                headers.append(h)
            length = next((int(h.split(b":",1)[1]) for h in headers if h.lower().startswith(b"content-length:")), 0)
            body = self.rfile.read(length) if length else b""
            log(service="http", peer=self.client_address[0], line=line[:120].decode("latin1"), line_bytes=len(line),
                header_bytes=sum(map(len, headers)), body_bytes=len(body), body_head=body[:200].decode("latin1"))
            self.wfile.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok")
        except OSError: pass

class Ws(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(10)
        try:
            line = self.rfile.readline(); key = None
            while True:
                h = self.rfile.readline()
                if h in (b"\r\n", b""): break
                if h.lower().startswith(b"sec-websocket-key:"): key = h.split(b":",1)[1].strip()
            acc = base64.b64encode(hashlib.sha1(key + b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11").digest())
            self.wfile.write(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: " + acc + b"\r\n\r\n")
            log(service="ws", event="handshake", line=line[:100].decode("latin1"))
            n = 0; total = 0
            while True:
                hdr = self.rfile.read(2)
                if len(hdr) < 2: break
                op = hdr[0] & 0x0f; ln = hdr[1] & 0x7f
                if ln == 126: ln = struct.unpack(">H", self.rfile.read(2))[0]
                elif ln == 127: ln = struct.unpack(">Q", self.rfile.read(8))[0]
                mask = self.rfile.read(4) if hdr[1] & 0x80 else b"\0\0\0\0"
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(self.rfile.read(ln)))
                if op == 8: break
                n += 1; total += len(data)
                log(service="ws", event="message", n=n, bytes=len(data), head=data[:40].decode("latin1"))
                self.wfile.write(bytes([0x81, 3]) + b"ack")
            log(service="ws", event="closed", messages=n, bytes=total)
        except OSError as e:
            log(service="ws", event="error", error=str(e))

def dns(ip):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(("0.0.0.0", 53))
    while True:
        q, peer = s.recvfrom(2048)
        i, labels = 12, []
        while q[i]:
            labels.append(q[i+1:i+1+q[i]].decode("latin1")); i += 1 + q[i]
        qtype = struct.unpack(">H", q[i+1:i+3])[0]
        name = ".".join(labels)
        log(service="dns", peer=peer[0], qname=name, qtype=qtype)
        ans = b""
        an = 0
        if qtype == 1:
            ans = b"\xc0\x0c\x00\x01\x00\x01\x00\x00\x00\x05\x00\x04" + socket.inet_aton(ip); an = 1
        resp = q[:2] + b"\x81\x80" + q[4:6] + struct.pack(">HHH", an, 0, 0) + q[12:i+5] + ans
        s.sendto(resp, peer)

class T(socketserver.ThreadingTCPServer):
    allow_reuse_address = True; daemon_threads = True
ip = socket.gethostbyname(socket.gethostname())
for port, h in ((9000, Raw), (53, Raw), (8081, Http), (8082, Ws)):
    threading.Thread(target=T(("0.0.0.0", port), h).serve_forever, daemon=True).start()
threading.Thread(target=dns, args=(ip,), daemon=True).start()
log(service="canary", event="up", ip=ip)
while True: time.sleep(3600)
