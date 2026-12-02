"""Tiny demo service for the lab. Standard library only."""
import json
import os
import signal
import socket
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

VERSION = os.environ.get("APP_VERSION", "dev")
MESSAGE = os.environ.get("MESSAGE", "Hello from Kubernetes")
STARTED = time.time()
READY_AFTER = float(os.environ.get("READY_AFTER_SECONDS", "2"))
requests_total = 0


class Handler(BaseHTTPRequestHandler):
    server_version = "hello"

    def log_message(self, fmt, *args):
        sys.stdout.write(json.dumps({"path": self.path, "status": args[1] if len(args) > 1 else "", "ts": time.time()}) + "\n")

    def _send(self, code, payload, ctype="application/json"):
        body = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        global requests_total
        requests_total += 1
        if self.path == "/":
            self._send(200, {"message": MESSAGE, "version": VERSION, "pod": socket.gethostname(),
                             "uptime_seconds": round(time.time() - STARTED, 1)})
        elif self.path == "/healthz":
            self._send(200, {"status": "ok"})
        elif self.path == "/readyz":
            ready = time.time() - STARTED >= READY_AFTER
            self._send(200 if ready else 503, {"ready": ready})
        elif self.path == "/metrics":
            text = (f"# TYPE hello_requests_total counter\nhello_requests_total {requests_total}\n"
                    f"# TYPE hello_uptime_seconds gauge\nhello_uptime_seconds {time.time() - STARTED:.1f}\n")
            self._send(200, text.encode(), "text/plain; version=0.0.4")
        else:
            self._send(404, {"error": "not found"})


def main():
    port = int(os.environ.get("PORT", "8080"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)

    # Kubernetes sends SIGTERM on rollout. shutdown() waits for serve_forever()
    # to return, so it must run on another thread or it would block forever.
    def stop(*_):
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, stop)
    print(json.dumps({"event": "start", "port": port, "version": VERSION}), flush=True)
    server.serve_forever()
    server.server_close()
    print(json.dumps({"event": "stopped"}), flush=True)


if __name__ == "__main__":
    main()
