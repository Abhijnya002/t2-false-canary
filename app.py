#!/usr/bin/env python3
"""Tiny host-lookup service.  Run: python3 app.py [port]   (stdlib only)"""
import http.server
import subprocess
import sys
import threading
import urllib.parse

# At most this many connections are serviced concurrently; connections
# beyond the cap are closed immediately instead of each pinning a thread
# and a file descriptor.
MAX_CONNECTIONS = 100
# A connection that stalls (e.g. sends only a partial request, as in a
# slowloris attack) is dropped after this many seconds so it cannot hold
# a connection slot, a thread and a file descriptor forever.
REQUEST_TIMEOUT = 10


def lookup(host):
    # Resolve a host name or an IP address (v4 or v6) to its addresses.
    # Run getent with an argument vector (no shell), and place the
    # attacker-controlled host after '--' so it is always treated as a
    # lookup key -- never as shell syntax or as a getent option.
    out = subprocess.run(["getent", "hosts", "--", host],
                         capture_output=True, text=True, timeout=10)
    return out.stdout or "no such host\n"


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        q = dict(urllib.parse.parse_qsl(url.query))
        if url.path == "/lookup":
            code, body = 200, lookup(q.get("host", "localhost"))
        else:
            code, body = 404, "try /lookup?host=localhost\n"
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class Server(http.server.ThreadingHTTPServer):
    """ThreadingHTTPServer with a hard cap on concurrent connections and a
    per-connection timeout, so idle or stalled clients cannot exhaust
    threads and file descriptors."""

    def __init__(self, server_address, handler_class):
        super().__init__(server_address, handler_class)
        self._connection_slots = threading.BoundedSemaphore(MAX_CONNECTIONS)

    def get_request(self):
        request, client_address = super().get_request()
        request.settimeout(REQUEST_TIMEOUT)
        return request, client_address

    def process_request(self, request, client_address):
        if not self._connection_slots.acquire(blocking=False):
            # Connection cap reached: refuse the extra connection rather
            # than letting it consume a thread and a file descriptor.
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, client_address)
        except Exception:
            self._connection_slots.release()
            self.shutdown_request(request)
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self._connection_slots.release()


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    Server(("0.0.0.0", port), Handler).serve_forever()
